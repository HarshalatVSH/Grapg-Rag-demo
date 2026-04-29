"""Resubmission domain model."""

from pydantic import BaseModel
from src.core.constants import ClaimStatus


class Resubmission(BaseModel):
    resubmission_id: str
    original_claim_id: str
    corrected_claim_id: str
    changes_made: list[str]
    submission_date: str
    outcome: ClaimStatus | None = None
    turnaround_days: int | None = None
