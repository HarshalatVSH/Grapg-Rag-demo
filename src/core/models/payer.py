"""Payer domain model."""

from pydantic import BaseModel


class Payer(BaseModel):
    payer_id: str
    name: str
    npi: str | None = None
    average_days_to_pay: float | None = None
