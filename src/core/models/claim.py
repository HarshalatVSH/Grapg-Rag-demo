"""Claim domain model."""

from datetime import date
from pydantic import BaseModel
from src.core.constants import ClaimStatus


class Claim(BaseModel):
    claim_id: str
    procedure_codes: list[str]
    billed_amount: float
    submission_date: date
    status: ClaimStatus
    payer_id: str
    patient_id: str | None = None
    provider_id: str | None = None
