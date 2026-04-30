"""Push graph-derived claim status updates back to Open Dental."""

from src.ingestion.pms.pms_client import OpenDentalClient, DOMAIN_TO_OD_STATUS
from src.core.constants import ClaimStatus


async def update_claim_status(
    client: OpenDentalClient,
    claim_id: str,
    status: ClaimStatus,
) -> None:
    """PATCH the claim status in Open Dental.

    claim_id is 'OD-{ClaimNum}' — strips prefix to get the integer ClaimNum.
    """
    od_num = int(claim_id.removeprefix("OD-"))
    od_status = DOMAIN_TO_OD_STATUS.get(status, "W")
    await client.update_claim_status(od_num, od_status)
