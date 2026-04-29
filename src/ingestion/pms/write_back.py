"""Push graph-derived claim status updates back to Open Dental."""

from src.ingestion.pms.pms_client import OpenDentalClient
from src.core.constants import ClaimStatus

_DOMAIN_TO_OD = {
    ClaimStatus.PENDING: 1,
    ClaimStatus.SUBMITTED: 2,
    ClaimStatus.ADJUDICATED: 4,
    ClaimStatus.DENIED: 5,
    ClaimStatus.PAID: 4,
}


async def update_claim_status(
    client: OpenDentalClient,
    claim_id: str,
    status: ClaimStatus,
) -> None:
    """PATCH the claim status in Open Dental after graph-based resolution.

    claim_id should be the numeric OD ClaimNum (strip 'OD-' prefix if present).
    """
    od_num = claim_id.removeprefix("OD-")
    od_status = _DOMAIN_TO_OD.get(status, 1)
    await client.update_claim_status(od_num, od_status)
