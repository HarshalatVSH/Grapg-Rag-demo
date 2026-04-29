"""CARC/RARC code tables, claim status enums, and shared constants."""

from enum import StrEnum


class ClaimStatus(StrEnum):
    SUBMITTED = "submitted"
    PENDING = "pending"
    ADJUDICATED = "adjudicated"
    DENIED = "denied"
    RESUBMITTED = "resubmitted"
    PAID = "paid"
    WRITTEN_OFF = "written_off"


class DenialCodeType(StrEnum):
    CARC = "CARC"  # Claim Adjustment Reason Code
    RARC = "RARC"  # Remittance Advice Remark Code


# Common CARC codes encountered in dental billing
COMMON_CARC_CODES: dict[str, str] = {
    "CO-45": "Charges exceed your contracted/legislated fee arrangement.",
    "PR-96": "Non-covered charge.",
    "PR-119": "Benefit maximum for this time period or occurrence has been reached.",
    "CO-4": "The service is inconsistent with the modifier.",
    "CO-11": "The diagnosis is inconsistent with the procedure.",
    "CO-97": "Payment is included in the allowance for another service.",
}
