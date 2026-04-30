"""Open Dental REST API client — aligned with OD API v22.2+.

Docs: https://www.opendental.com/site/apispecification.html
Authentication: Authorization: ODFHIR <DeveloperKey>/<CustomerKey>

ClaimStatus characters (from OD docs):
  U = Unsent
  H = Hold until pri received
  W = Waiting in queue
  S = Sent
  R = Received
  I = Hold for In Process
"""

import httpx
from datetime import date
from src.core.config import settings
from src.core.models.claim import Claim
from src.core.models.payer import Payer
from src.core.constants import ClaimStatus

# Map OD single-char status → our ClaimStatus enum
OD_STATUS_MAP: dict[str, ClaimStatus] = {
    "U": ClaimStatus.SUBMITTED,    # Unsent → treat as submitted (being prepared)
    "H": ClaimStatus.PENDING,      # Hold until pri received
    "W": ClaimStatus.PENDING,      # Waiting in queue
    "S": ClaimStatus.SUBMITTED,    # Sent to payer
    "R": ClaimStatus.ADJUDICATED,  # Received (payer responded)
    "I": ClaimStatus.PENDING,      # Hold for In Process
}

# Reverse map for write-back
DOMAIN_TO_OD_STATUS: dict[ClaimStatus, str] = {
    ClaimStatus.PENDING:      "W",
    ClaimStatus.SUBMITTED:    "S",
    ClaimStatus.ADJUDICATED:  "R",
    ClaimStatus.PAID:         "R",
    ClaimStatus.DENIED:       "R",
}


class OpenDentalClient:
    def __init__(self) -> None:
        dev_key = settings.open_dental_developer_key.strip()
        cust_key = settings.open_dental_customer_key.strip()
        self._client = httpx.AsyncClient(
            base_url=settings.open_dental_base_url.strip(),
            headers={
                "Authorization": f"ODFHIR {dev_key}/{cust_key}",
                "Content-Type": "application/json",
            },
            timeout=30.0,
        )

    # ── Claims ───────────────────────────────────────────────────────────────

    async def get_claims(
        self,
        pat_num: int | None = None,
        claim_status: str | None = None,   # U H W S R I
        claim_type: str | None = None,      # P S PreAuth Cap Other
        plan_num: int | None = None,
        sec_date_t_edit: str | None = None, # "yyyy-mm-dd HH:mm:ss"
        date_from: date | None = None,      # filters locally on DateService
        date_to: date | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[dict]:
        """GET /claims — fetch claims matching the given filters.

        OD paginates via Limit/Offset query params.
        date_from / date_to are applied client-side on DateService since OD
        doesn't expose DateService range filters directly.
        """
        params: dict = {}
        if pat_num is not None:
            params["PatNum"] = pat_num
        if claim_status:
            params["ClaimStatus"] = claim_status
        if claim_type:
            params["ClaimType"] = claim_type
        if plan_num is not None:
            params["PlanNum"] = plan_num
        if sec_date_t_edit:
            params["SecDateTEdit"] = sec_date_t_edit
        if limit:
            params["Limit"] = limit
        if offset:
            params["Offset"] = offset

        resp = await self._client.get("/claims", params=params)
        resp.raise_for_status()
        claims = resp.json()

        # Client-side date filter on DateService
        if date_from or date_to:
            filtered = []
            for c in claims:
                svc_date = _parse_od_date(c.get("DateService"))
                if svc_date is None:
                    continue
                if date_from and svc_date < date_from:
                    continue
                if date_to and svc_date > date_to:
                    continue
                filtered.append(c)
            return filtered

        return claims

    async def get_claim(self, claim_num: int) -> dict:
        """GET /claims/{ClaimNum}"""
        resp = await self._client.get(f"/claims/{claim_num}")
        resp.raise_for_status()
        return resp.json()

    async def get_claim_procedures(self, claim_num: int) -> list[dict]:
        """GET /claimprocedures?ClaimNum=X — ADA procedure codes per claim."""
        resp = await self._client.get("/claimprocedures", params={"ClaimNum": claim_num})
        resp.raise_for_status()
        return resp.json()

    # ── Insurance plans & carriers ───────────────────────────────────────────

    async def get_insplans(self, limit: int = 200) -> list[dict]:
        """GET /insplans"""
        resp = await self._client.get("/insplans", params={"Limit": limit})
        resp.raise_for_status()
        return resp.json()

    async def get_carrier(self, carrier_num: int) -> dict:
        """GET /carriers/{CarrierNum}"""
        resp = await self._client.get(f"/carriers/{carrier_num}")
        resp.raise_for_status()
        return resp.json()

    # ── Claim payments ───────────────────────────────────────────────────────

    async def get_claim_payments(self, claim_num: int) -> list[dict]:
        """GET /claimpayments?ClaimNum=X"""
        resp = await self._client.get("/claimpayments", params={"ClaimNum": claim_num})
        resp.raise_for_status()
        return resp.json()

    # ── Write-back ───────────────────────────────────────────────────────────

    async def update_claim_status(self, claim_num: int, od_status: str) -> dict:
        """PATCH /claims/{ClaimNum} — push resolved status back to Open Dental."""
        resp = await self._client.patch(
            f"/claims/{claim_num}",
            json={"ClaimStatus": od_status},
        )
        resp.raise_for_status()
        return resp.json()

    async def aclose(self) -> None:
        await self._client.aclose()

    # ── Domain model converters ──────────────────────────────────────────────

    def to_claim(self, raw: dict, procedure_codes: list[str] | None = None) -> Claim:
        """Convert an Open Dental claim dict to our Claim domain model.

        Uses the exact field names from the OD API spec:
        ClaimNum, PatNum, DateService, ClaimStatus (char), PlanNum,
        ProvTreat, ClaimFee, InsPayAmt, WriteOff, ClaimType
        """
        od_status_char = str(raw.get("ClaimStatus", "W")).strip()
        domain_status = OD_STATUS_MAP.get(od_status_char, ClaimStatus.PENDING)

        # If InsPayAmt > 0 and status is R, treat as paid
        ins_pay = float(raw.get("InsPayAmt", 0) or 0)
        if od_status_char == "R" and ins_pay > 0:
            domain_status = ClaimStatus.PAID

        svc_date = _parse_od_date(raw.get("DateService")) or date.today()

        return Claim(
            claim_id=f"OD-{raw['ClaimNum']}",
            procedure_codes=procedure_codes or [],
            billed_amount=float(raw.get("ClaimFee", 0) or 0),
            submission_date=svc_date,
            status=domain_status,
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
    """Parse OD date strings: '2022-07-16', '0001-01-01T00:00:00', '0001-01-01'."""
    if not raw:
        return None
    try:
        d = raw[:10]
        parsed = date.fromisoformat(d)
        return None if parsed.year < 2000 else parsed
    except (ValueError, TypeError):
        return None
