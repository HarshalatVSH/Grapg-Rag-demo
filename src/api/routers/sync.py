"""Open Dental sync endpoints.

POST /sync/open-dental/claims   — pull claims from OD into graph
POST /sync/open-dental/status   — push resolved status back to OD
GET  /sync/status               — connection health check for OD
"""

from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from neo4j import AsyncDriver
from src.api.dependencies import get_neo4j, get_database
from src.api.middleware.auth import get_current_user, CurrentUser, require_role
from src.core.audit import log_action
from src.core.config import settings
from src.graph import graph_builder
from src.ingestion.pms.pms_client import OpenDentalClient
from src.ingestion.pms.write_back import update_claim_status
from src.core.constants import ClaimStatus

router = APIRouter()


def _get_od_client() -> OpenDentalClient:
    if not settings.open_dental_developer_key.strip():
        raise HTTPException(
            status_code=503,
            detail="Open Dental not configured — set OPEN_DENTAL_DEVELOPER_KEY and OPEN_DENTAL_CUSTOMER_KEY in .env",
        )
    return OpenDentalClient()


# ── Sync claims from OD → graph ──────────────────────────────────────────────

class SyncClaimsRequest(BaseModel):
    claim_status: str | None = None   # U H W S R I  (OD single-char)
    claim_type: str | None = None     # P S PreAuth Cap Other
    date_from: date | None = None
    date_to: date | None = None
    sec_date_t_edit: str | None = None  # "yyyy-mm-dd HH:mm:ss" — claims edited after this
    limit: int = 100


class SyncClaimsResponse(BaseModel):
    synced: int
    skipped: int
    errors: list[str]
    claim_ids: list[str]


@router.post("/open-dental/claims", response_model=SyncClaimsResponse)
async def sync_od_claims(
    body: SyncClaimsRequest,
    driver: AsyncDriver = Depends(get_neo4j),
    database: str = Depends(get_database),
    user: CurrentUser = Depends(require_role("admin", "biller")),
) -> SyncClaimsResponse:
    """Pull claims from Open Dental and upsert them into the Neo4j graph."""
    client = _get_od_client()
    synced = skipped = 0
    errors: list[str] = []
    synced_ids: list[str] = []

    try:
        raw_claims = await client.get_claims(
            claim_status=body.claim_status,
            claim_type=body.claim_type,
            date_from=body.date_from,
            date_to=body.date_to,
            sec_date_t_edit=body.sec_date_t_edit,
            limit=body.limit,
        )

        for raw in raw_claims:
            claim_num = raw.get("ClaimNum")
            try:
                # Fetch ADA procedure codes attached to this claim
                procs = []
                try:
                    procs = await client.get_claim_procedures(claim_num)
                except Exception:
                    pass  # proceed without procedure codes if endpoint unavailable
                ada_codes = [p.get("ProcCode", "") for p in procs if p.get("ProcCode")]

                claim = client.to_claim(raw, procedure_codes=ada_codes)
                await graph_builder.ingest_claim(driver, database, claim)
                synced_ids.append(claim.claim_id)
                synced += 1
            except Exception as exc:
                errors.append(f"ClaimNum {claim_num}: {exc}")
                skipped += 1

    finally:
        await client.aclose()

    await log_action(
        driver, database,
        user_id=user.user_id,
        user_email=user.email,
        action="sync_od_claims",
        resource_type="Claim",
        outcome=f"synced={synced} skipped={skipped}",
    )

    return SyncClaimsResponse(synced=synced, skipped=skipped, errors=errors, claim_ids=synced_ids)


# ── Write status back to OD ──────────────────────────────────────────────────

class WriteBackRequest(BaseModel):
    claim_id: str
    status: ClaimStatus


@router.post("/open-dental/status")
async def write_back_status(
    body: WriteBackRequest,
    driver: AsyncDriver = Depends(get_neo4j),
    database: str = Depends(get_database),
    user: CurrentUser = Depends(require_role("admin", "biller")),
) -> dict:
    """Push a claim's resolved status from the graph back into Open Dental."""
    client = _get_od_client()
    try:
        await update_claim_status(client, body.claim_id, body.status)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Open Dental write-back failed: {exc}")
    finally:
        await client.aclose()

    await log_action(
        driver, database,
        user_id=user.user_id,
        user_email=user.email,
        action="write_back_status",
        resource_type="Claim",
        resource_id=body.claim_id,
        outcome=body.status,
    )

    return {"claim_id": body.claim_id, "status": body.status, "written_back": True}


# ── Connection health ────────────────────────────────────────────────────────

@router.get("/status")
async def sync_health(user: CurrentUser = Depends(get_current_user)) -> dict:
    """Check if Open Dental API is reachable."""
    if not settings.open_dental_developer_key.strip():
        return {"open_dental": "not_configured"}

    client = _get_od_client()
    try:
        claims = await client.get_claims(limit=1)
        return {"open_dental": "connected", "sample_claim_count": len(claims)}
    except Exception as exc:
        return {"open_dental": "unreachable", "detail": str(exc)}
    finally:
        await client.aclose()
