"""Per-segment handlers for 835 EDI parsing (CLP, CAS, REF, AMT, NM1)."""

from typing import Any


def handle_clp(elements: list[str]) -> dict[str, Any]:
    """CLP — Claim Payment Information.

    CLP01 patient control number, CLP02 claim status code,
    CLP03 total charge, CLP04 payment amount, CLP05 patient responsibility,
    CLP06 claim filing indicator, CLP07 payer claim control number.
    """
    return {
        "patient_control_number": _get(elements, 0),
        "claim_status_code": _get(elements, 1),
        "total_charge": _float(elements, 2),
        "payment_amount": _float(elements, 3),
        "patient_responsibility": _float(elements, 4),
        "claim_filing_indicator": _get(elements, 5),
        "payer_claim_control_number": _get(elements, 6),
    }


def handle_cas(elements: list[str]) -> dict[str, Any]:
    """CAS — Claim Adjustment. Returns list of (group, reason_code, amount) tuples.

    CAS segments repeat in triplets: CAS01 group code, then pairs of
    (reason_code, adjusted_amount) up to 6 pairs per segment.
    """
    group = _get(elements, 0)
    adjustments = []
    # Triplets start at index 1: reason_code at 1,4,7... amount at 2,5,8...
    i = 1
    while i < len(elements) - 1:
        code = _get(elements, i)
        amount = _float(elements, i + 1)
        if code:
            adjustments.append({"group": group, "reason_code": code, "amount": amount})
        i += 3
    return {"group": group, "adjustments": adjustments}


def handle_ref(elements: list[str]) -> dict[str, Any]:
    """REF — Reference Identification."""
    return {
        "qualifier": _get(elements, 0),
        "value": _get(elements, 1),
    }


def handle_amt(elements: list[str]) -> dict[str, Any]:
    """AMT — Monetary Amount (allowed, deductible, etc.)."""
    return {
        "qualifier": _get(elements, 0),
        "amount": _float(elements, 1),
    }


def handle_nm1(elements: list[str]) -> dict[str, Any]:
    """NM1 — Individual or Organizational Name."""
    return {
        "entity_id": _get(elements, 0),
        "entity_type": _get(elements, 1),
        "last_name": _get(elements, 2),
        "first_name": _get(elements, 3),
        "id_qualifier": _get(elements, 7),
        "id_value": _get(elements, 8),
    }


def handle_dtm(elements: list[str]) -> dict[str, Any]:
    """DTM — Date/Time Reference."""
    return {
        "qualifier": _get(elements, 0),
        "date": _get(elements, 1),
    }


# ── helpers ──────────────────────────────────────────────────────────────────

def _get(elements: list[str], idx: int, default: str = "") -> str:
    try:
        return elements[idx].strip() if elements[idx] else default
    except IndexError:
        return default


def _float(elements: list[str], idx: int) -> float:
    try:
        return float(elements[idx])
    except (IndexError, ValueError, TypeError):
        return 0.0
