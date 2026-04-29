"""Maps raw EDI field dictionaries to domain models."""

import uuid
from src.core.models.eob import EOB
from src.core.models.denial import Denial


def to_eob(raw: dict) -> EOB:
    """Convert a parsed CLP segment dict (with nested NM1/DTM/AMT data) to an EOB."""
    claim_id = raw.get("patient_control_number") or raw.get("payer_claim_control_number") or str(uuid.uuid4())
    return EOB(
        eob_id=f"EOB-{claim_id}",
        claim_id=claim_id,
        payer_id=raw.get("payer_id", "UNKNOWN"),
        adjudication_date=raw.get("adjudication_date", ""),
        allowed_amount=raw.get("allowed_amount", raw.get("total_charge", 0.0)),
        paid_amount=raw.get("payment_amount", 0.0),
        patient_responsibility=raw.get("patient_responsibility", 0.0),
        denial_codes=raw.get("denial_codes", []),
        raw_text=raw.get("raw_text"),
    )


def to_denial(claim_id: str, raw_cas: dict) -> Denial:
    """Convert a parsed CAS adjustment dict to a Denial domain model."""
    code = raw_cas.get("reason_code", "")
    group = raw_cas.get("group", "CO")
    # Normalise to CO-XX / PR-XX format
    if not code.startswith(("CO-", "PR-", "OA-", "PI-")):
        code = f"{group}-{code}"
    return Denial(
        claim_id=claim_id,
        denial_code=code,
        denial_date=raw_cas.get("date", ""),
        denial_reason=raw_cas.get("description", ""),
    )
