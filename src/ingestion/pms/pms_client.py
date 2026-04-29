"""Open Dental REST API client.

Open Dental exposes a REST API at /api/v1 (available in OD 21.1+).
Docs: https://www.opendental.com/site/apispecification.html

Authentication: two-header scheme
  Authorization: ODFHIR <DeveloperKey>/<CustomerKey>

This client fetches claims, patients, and insurance data and converts
them into domain models that graph_builder can ingest.
"""

import httpx
from datetime import date, timedelta
from src.core.config import settings
from src.core.models.claim import Claim
from src.core.models.payer import Payer
from src.core.constants import ClaimStatus


class OpenDentalClient:
    def __init__(self) -> None:
        dev_key = settings.open_dental_developer_key
        cust_key = settings.open_dental_customer_key
        self._client = httpx.AsyncClient(
            base_url=settings.open_dental_base_url,
            headers={
                "Authorization": f"ODFHIR {dev_key}/{cust_key}",
                "Content-Type": "application/json",
            },
            timeout=30.0,
        )

    # ── Claims ──────────────────────────────────────────────────────────────

    async def get_claims(
        self,
        date_from: date | None = None,
        date_to: date | None = None,
        status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[dict]:
        """Fetch raw claim records from Open Dental.

        OD claim statuses: 0=Received, 1=Pending, 2=Sent, 4=Accepted, 5=Denied
        """
        params: dict = {"Limit": limit, "Offset": offset}
        if date_from:
            params["DateServiceStart"] = date_from.isoformat()
        if date_to:
            params["DateServiceEnd"] = date_to.isoformat()
        if status:
            params["ClaimStatus"] = status

        resp = await self._client.get("/claims", params=params)
        resp.raise_for_status()
        return resp.json()

    async def get_claim(self, claim_id: str) -> dict:
        resp = await self._client.get(f"/claims/{claim_id}")
        resp.raise_for_status()
        return resp.json()

    async def get_claim_procedures(self, claim_id: str) -> list[dict]:
        """ClaimProcs attached to a claim — contain ADA codes and amounts."""
        resp = await self._client.get("/claimprocedures", params={"ClaimNum": claim_id})
        resp.raise_for_status()
        return resp.json()

    # ── Insurance / Payers ──────────────────────────────────────────────────

    async def get_insurances(self, limit: int = 200) -> list[dict]:
        resp = await self._client.get("/insplans", params={"Limit": limit})
        resp.raise_for_status()
        return resp.json()

    async def get_carrier(self, carrier_num: int) -> dict:
        resp = await self._client.get(f"/carriers/{carrier_num}")
        resp.raise_for_status()
        return resp.json()

    # ── EOBs / Payments ─────────────────────────────────────────────────────

    async def get_claim_payments(self, claim_id: str) -> list[dict]:
        resp = await self._client.get("/claimpayments", params={"ClaimNum": claim_id})
        resp.raise_for_status()
        return resp.json()

    # ── Write-back ──────────────────────────────────────────────────────────

    async def update_claim_status(self, claim_id: str, status_code: int) -> dict:
        """PATCH claim status back into Open Dental after graph-based resolution.

        OD status codes: 0=Received, 1=Pending, 2=Sent, 4=Accepted, 5=Denied
        """
        resp = await self._client.patch(
            f"/claims/{claim_id}",
            json={"ClaimStatus": status_code},
        )
        resp.raise_for_status()
        return resp.json()

    async def aclose(self) -> None:
        await self._client.aclose()

    # ── Domain model converters ─────────────────────────────────────────────

    @staticmethod
    def od_status_to_domain(od_status: int) -> ClaimStatus:
        """Map Open Dental integer status to our ClaimStatus enum."""
        mapping = {
            0: ClaimStatus.PENDING,
            1: ClaimStatus.PENDING,
            2: ClaimStatus.SUBMITTED,
            4: ClaimStatus.ADJUDICATED,
            5: ClaimStatus.DENIED,
        }
        return mapping.get(od_status, ClaimStatus.PENDING)

    def to_claim(self, raw: dict, procedure_codes: list[str] | None = None) -> Claim:
        """Convert an Open Dental claim dict to our Claim domain model."""
        od_status = int(raw.get("ClaimStatus", 0))
        return Claim(
            claim_id=f"OD-{raw['ClaimNum']}",
            procedure_codes=procedure_codes or [],
            billed_amount=float(raw.get("ClaimFee", 0)),
            submission_date=_parse_od_date(raw.get("DateService")) or date.today(),
            status=self.od_status_to_domain(od_status),
            payer_id=f"INS-{raw.get('PlanNum', 'UNKNOWN')}",
            patient_id=str(raw.get("PatNum", "")),
            provider_id=str(raw.get("ProvTreat", "")),
        )

    def to_payer(self, carrier: dict) -> Payer:
        return Payer(
            payer_id=f"CARRIER-{carrier['CarrierNum']}",
            name=carrier.get("CarrierName", "Unknown"),
            npi=carrier.get("ElectronicIDNum"),
        )


def _parse_od_date(raw: str | None) -> date | None:
    if not raw:
        return None
    try:
        # OD dates come as "0001-01-01T00:00:00" or "2024-03-15T00:00:00"
        d = raw[:10]
        parsed = date.fromisoformat(d)
        return None if parsed.year < 2000 else parsed
    except (ValueError, TypeError):
        return None
