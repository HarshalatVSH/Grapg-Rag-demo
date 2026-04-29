"""Denial and CARC/RARC domain models."""

from pydantic import BaseModel
from src.core.constants import DenialCodeType


class DenialCode(BaseModel):
    code: str
    code_type: DenialCodeType
    description: str
    resolution_notes: str | None = None


class Denial(BaseModel):
    claim_id: str
    denial_code: str
    denial_date: str
    denial_reason: str | None = None
