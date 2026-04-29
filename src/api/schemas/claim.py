"""Pydantic schemas for claim request/response."""

from datetime import date
from pydantic import BaseModel, Field
from src.core.constants import ClaimStatus


class ClaimCreate(BaseModel):
    claim_id: str | None = None
    procedure_codes: list[str] = Field(..., min_length=1)
    billed_amount: float = Field(..., gt=0)
    submission_date: date
    payer_id: str
    patient_id: str | None = None
    provider_id: str | None = None


class ClaimResponse(BaseModel):
    claim_id: str
    procedure_codes: list[str]
    billed_amount: float
    submission_date: str
    status: str
    payer_id: str
    payer_name: str | None = None
    denial_codes: list[str] = []
    patient_id: str | None = None
    provider_id: str | None = None


class ClaimListResponse(BaseModel):
    claims: list[ClaimResponse]
    total: int
