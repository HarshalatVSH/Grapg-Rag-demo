"""Input validation before writing to the graph."""

from src.core.models.claim import Claim
from src.core.exceptions import IngestionError


def validate_claim(claim: Claim) -> None:
    if not claim.claim_id:
        raise IngestionError("claim_id is required")
    if claim.billed_amount < 0:
        raise IngestionError(f"billed_amount cannot be negative: {claim.billed_amount}")
