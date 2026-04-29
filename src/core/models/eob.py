"""EOB (Explanation of Benefits) domain model."""

from pydantic import BaseModel


class EOB(BaseModel):
    eob_id: str
    claim_id: str
    payer_id: str
    adjudication_date: str
    allowed_amount: float
    paid_amount: float
    patient_responsibility: float
    denial_codes: list[str] = []
    raw_text: str | None = None
