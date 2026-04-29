"""Core 835 EDI remittance file parser.

Parses X12 835 transaction sets into structured EOB domain models.
Entry point: parse_835_file(path) -> list[EOB]

X12 envelope: ISA/IEA (interchange) → GS/GE (functional group) → ST/SE (transaction set)
Within each ST-835: BPR (payment), TRN (trace), N1 (payer/payee), CLP (claim), CAS (adjustments)
"""

from pathlib import Path
from src.core.models.eob import EOB
from src.core.exceptions import EDIParseError
from src.ingestion.edi.segment_handlers import (
    handle_clp, handle_cas, handle_ref, handle_amt, handle_nm1, handle_dtm,
)
from src.ingestion.edi.normalizer import to_eob, to_denial


def parse_835_file(path: Path) -> list[EOB]:
    """Parse an 835 EDI file and return a list of EOB models."""
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise EDIParseError(f"Cannot read file {path}: {exc}") from exc
    transactions = _split_transactions(raw)
    eobs = []
    for tx in transactions:
        try:
            eobs.extend(_parse_transaction(tx))
        except Exception as exc:
            raise EDIParseError(f"Failed to parse transaction: {exc}") from exc
    return eobs


def parse_835_text(raw: str) -> list[EOB]:
    """Parse 835 EDI content from a string (used by upload endpoint)."""
    transactions = _split_transactions(raw)
    eobs = []
    for tx in transactions:
        eobs.extend(_parse_transaction(tx))
    return eobs


# ── internal ──────────────────────────────────────────────────────────────────

def _split_transactions(raw: str) -> list[str]:
    """Split raw EDI into individual ST/SE transaction sets."""
    # Detect element separator from ISA segment (position 3)
    # ISA is always 106 chars with fixed-width fields
    if not raw.startswith("ISA"):
        raise EDIParseError("File does not start with ISA segment")

    element_sep = raw[3]       # ISA element separator (position 3)
    segment_sep = raw[105]     # ISA segment terminator (last char of ISA)

    segments = [s.strip() for s in raw.split(segment_sep) if s.strip()]

    transactions: list[str] = []
    current: list[str] = []
    in_tx = False

    for seg in segments:
        tag = seg.split(element_sep)[0]
        if tag == "ST":
            in_tx = True
            current = [seg]
        elif tag == "SE":
            current.append(seg)
            transactions.append(segment_sep.join(current))
            current = []
            in_tx = False
        elif in_tx:
            current.append(seg)

    return transactions


def _parse_transaction(transaction: str) -> list[EOB]:
    """Parse a single ST-835 transaction into one EOB per CLP segment."""
    # Re-detect separators from the ISA if present; otherwise infer from ST
    element_sep = "*"
    segment_sep = "~"

    # Find separator from context — look for ST segment
    segs = [s.strip() for s in transaction.split(segment_sep) if s.strip()]

    payer_id = "UNKNOWN"
    payer_name = ""
    adjudication_date = ""
    eobs: list[EOB] = []

    # State machine: walk segments, accumulate per-claim state
    current_clp: dict | None = None
    current_cas_list: list[dict] = []
    current_amt: dict = {}
    current_ref: list[dict] = []
    current_date = ""

    def _flush_claim() -> None:
        nonlocal current_clp, current_cas_list, current_amt, current_ref
        if current_clp is None:
            return
        raw = {
            **current_clp,
            "payer_id": payer_id,
            "adjudication_date": adjudication_date or current_date,
            "allowed_amount": current_amt.get("B6", current_clp.get("total_charge", 0.0)),
            "denial_codes": [
                f"{a['group']}-{a['reason_code']}"
                for cas in current_cas_list
                for a in cas.get("adjustments", [])
                if a.get("reason_code")
            ],
            "raw_text": transaction[:500],
        }
        eobs.append(to_eob(raw))
        current_clp = None
        current_cas_list = []
        current_amt = {}
        current_ref = []

    for seg in segs:
        parts = seg.split(element_sep)
        tag = parts[0]
        elements = parts[1:]

        if tag == "NM1":
            nm1 = handle_nm1(elements)
            # PR = payer, PE = payee
            if nm1["entity_id"] == "PR":
                payer_id = nm1.get("id_value") or payer_id
                payer_name = nm1.get("last_name") or payer_name

        elif tag == "DTM":
            dtm = handle_dtm(elements)
            if dtm["qualifier"] in ("405", "472"):   # production date / adjudication
                adjudication_date = _format_date(dtm["date"])
            current_date = _format_date(dtm["date"])

        elif tag == "CLP":
            _flush_claim()
            current_clp = handle_clp(elements)

        elif tag == "CAS" and current_clp is not None:
            current_cas_list.append(handle_cas(elements))

        elif tag == "AMT" and current_clp is not None:
            amt = handle_amt(elements)
            current_amt[amt["qualifier"]] = amt["amount"]

        elif tag == "REF" and current_clp is not None:
            current_ref.append(handle_ref(elements))

        elif tag == "SE":
            _flush_claim()

    return eobs


def _format_date(raw: str) -> str:
    """Convert YYYYMMDD → YYYY-MM-DD."""
    raw = raw.strip()
    if len(raw) == 8 and raw.isdigit():
        return f"{raw[:4]}-{raw[4:6]}-{raw[6:]}"
    return raw
