"""Seed Neo4j with rich dummy data — 25 claims, 5 payers, 8 denial codes, 5 resubmissions.

Generates OpenAI embeddings (text-embedding-3-small, 1536 dims) for every
Claim and DenialCode node to enable vector similarity search in RAG queries.
"""

import asyncio
from datetime import date
from src.core.config import settings
from src.graph.connection import get_driver, close_driver
from src.graph.schema.constraints import apply_constraints
from src.graph.schema.indexes import apply_indexes
from src.graph import graph_builder
from src.graph.nodes import payer as payer_node, denial_code as dc_node
from src.graph.edges import resolved_by as resolved_by_edge
from src.core.models.claim import Claim
from src.core.models.payer import Payer
from src.core.models.denial import Denial, DenialCode
from src.core.models.eob import EOB
from src.core.models.resubmission import Resubmission
from src.core.constants import ClaimStatus, DenialCodeType
from src.rag.llm.embedder import embed_batch, claim_text, denial_text


# ── Payers ────────────────────────────────────────────────────────────────────
PAYERS = [
    Payer(payer_id="AETNA",    name="Aetna Dental",  average_days_to_pay=22.5),
    Payer(payer_id="CIGNA",    name="Cigna",          average_days_to_pay=18.0),
    Payer(payer_id="DELTA",    name="Delta Dental",   average_days_to_pay=14.5),
    Payer(payer_id="METLIFE",  name="MetLife",        average_days_to_pay=25.0),
    Payer(payer_id="GUARDIAN", name="Guardian",       average_days_to_pay=20.0),
]

# ── Denial Codes ──────────────────────────────────────────────────────────────
DENIAL_CODES = [
    DenialCode(code="CO-45",  code_type=DenialCodeType.CARC, description="Charges exceed contracted/legislated fee arrangement."),
    DenialCode(code="PR-96",  code_type=DenialCodeType.CARC, description="Non-covered charge."),
    DenialCode(code="PR-119", code_type=DenialCodeType.CARC, description="Benefit maximum for this time period or occurrence has been reached."),
    DenialCode(code="CO-4",   code_type=DenialCodeType.CARC, description="Service is inconsistent with the modifier."),
    DenialCode(code="CO-11",  code_type=DenialCodeType.CARC, description="Diagnosis is inconsistent with the procedure."),
    DenialCode(code="CO-97",  code_type=DenialCodeType.CARC, description="Payment is included in the allowance for another service."),
    DenialCode(code="PR-204", code_type=DenialCodeType.CARC, description="Service/equipment/drug is not covered under the patient's current benefit plan."),
    DenialCode(code="CO-16",  code_type=DenialCodeType.CARC, description="Claim/service lacks information or has submission/billing error(s)."),
]

# ── Claims ────────────────────────────────────────────────────────────────────
CLAIMS = [
    Claim(claim_id="C001", procedure_codes=["D4341"],        billed_amount=250.00,  submission_date=date(2026,1,10),  status=ClaimStatus.DENIED,      payer_id="AETNA",    patient_id="PT001"),
    Claim(claim_id="C002", procedure_codes=["D0330"],        billed_amount=180.00,  submission_date=date(2026,1,12),  status=ClaimStatus.PAID,        payer_id="CIGNA",    patient_id="PT002"),
    Claim(claim_id="C003", procedure_codes=["D2140"],        billed_amount=145.00,  submission_date=date(2026,1,15),  status=ClaimStatus.PAID,        payer_id="DELTA",    patient_id="PT003"),
    Claim(claim_id="C004", procedure_codes=["D1110"],        billed_amount=120.00,  submission_date=date(2026,1,18),  status=ClaimStatus.PAID,        payer_id="METLIFE",  patient_id="PT004"),
    Claim(claim_id="C005", procedure_codes=["D0120"],        billed_amount=65.00,   submission_date=date(2026,1,20),  status=ClaimStatus.SUBMITTED,   payer_id="GUARDIAN", patient_id="PT005"),
    Claim(claim_id="C006", procedure_codes=["D2740"],        billed_amount=980.00,  submission_date=date(2026,1,22),  status=ClaimStatus.DENIED,      payer_id="AETNA",    patient_id="PT006"),
    Claim(claim_id="C007", procedure_codes=["D3310"],        billed_amount=750.00,  submission_date=date(2026,1,25),  status=ClaimStatus.PAID,        payer_id="CIGNA",    patient_id="PT007"),
    Claim(claim_id="C008", procedure_codes=["D4341","D4342"],billed_amount=480.00,  submission_date=date(2026,1,28),  status=ClaimStatus.RESUBMITTED, payer_id="DELTA",    patient_id="PT008"),
    Claim(claim_id="C009", procedure_codes=["D2950","D2140"],billed_amount=520.00,  submission_date=date(2026,2,1),   status=ClaimStatus.DENIED,      payer_id="METLIFE",  patient_id="PT009"),
    Claim(claim_id="C010", procedure_codes=["D7140"],        billed_amount=185.00,  submission_date=date(2026,2,3),   status=ClaimStatus.PAID,        payer_id="GUARDIAN", patient_id="PT010"),
    Claim(claim_id="C011", procedure_codes=["D0210"],        billed_amount=145.00,  submission_date=date(2026,2,5),   status=ClaimStatus.SUBMITTED,   payer_id="AETNA",    patient_id="PT011"),
    Claim(claim_id="C012", procedure_codes=["D5110"],        billed_amount=1850.00, submission_date=date(2026,2,8),   status=ClaimStatus.WRITTEN_OFF, payer_id="CIGNA",    patient_id="PT012"),
    Claim(claim_id="C013", procedure_codes=["D6010"],        billed_amount=2400.00, submission_date=date(2026,2,10),  status=ClaimStatus.DENIED,      payer_id="DELTA",    patient_id="PT013"),
    Claim(claim_id="C014", procedure_codes=["D3330"],        billed_amount=890.00,  submission_date=date(2026,2,12),  status=ClaimStatus.PAID,        payer_id="METLIFE",  patient_id="PT014"),
    Claim(claim_id="C015", procedure_codes=["D2330"],        billed_amount=280.00,  submission_date=date(2026,2,15),  status=ClaimStatus.RESUBMITTED, payer_id="GUARDIAN", patient_id="PT015"),
    Claim(claim_id="C016", procedure_codes=["D8080"],        billed_amount=3200.00, submission_date=date(2026,2,18),  status=ClaimStatus.DENIED,      payer_id="AETNA",    patient_id="PT016"),
    Claim(claim_id="C017", procedure_codes=["D0150"],        billed_amount=95.00,   submission_date=date(2026,2,20),  status=ClaimStatus.PAID,        payer_id="CIGNA",    patient_id="PT017"),
    Claim(claim_id="C018", procedure_codes=["D2160"],        billed_amount=195.00,  submission_date=date(2026,2,22),  status=ClaimStatus.SUBMITTED,   payer_id="DELTA",    patient_id="PT018"),
    Claim(claim_id="C019", procedure_codes=["D7210"],        billed_amount=320.00,  submission_date=date(2026,2,25),  status=ClaimStatus.RESUBMITTED, payer_id="METLIFE",  patient_id="PT019"),
    Claim(claim_id="C020", procedure_codes=["D4381"],        billed_amount=210.00,  submission_date=date(2026,2,28),  status=ClaimStatus.PAID,        payer_id="GUARDIAN", patient_id="PT020"),
    Claim(claim_id="C021", procedure_codes=["D2740","D2950"],billed_amount=1450.00, submission_date=date(2026,3,2),   status=ClaimStatus.WRITTEN_OFF, payer_id="AETNA",    patient_id="PT021"),
    Claim(claim_id="C022", procedure_codes=["D1120"],        billed_amount=78.00,   submission_date=date(2026,3,5),   status=ClaimStatus.DENIED,      payer_id="CIGNA",    patient_id="PT022"),
    Claim(claim_id="C023", procedure_codes=["D9230"],        billed_amount=185.00,  submission_date=date(2026,3,8),   status=ClaimStatus.SUBMITTED,   payer_id="METLIFE",  patient_id="PT023"),
    Claim(claim_id="C024", procedure_codes=["D7240"],        billed_amount=410.00,  submission_date=date(2026,3,10),  status=ClaimStatus.RESUBMITTED, payer_id="GUARDIAN", patient_id="PT024"),
    Claim(claim_id="C025", procedure_codes=["D9940"],        billed_amount=245.00,  submission_date=date(2026,3,12),  status=ClaimStatus.PAID,        payer_id="DELTA",    patient_id="PT025"),
]

# ── Denials ───────────────────────────────────────────────────────────────────
DENIALS = [
    Denial(claim_id="C001", denial_code="PR-96",  denial_date="2026-01-24"),
    Denial(claim_id="C006", denial_code="CO-97",  denial_date="2026-02-05"),
    Denial(claim_id="C006", denial_code="CO-45",  denial_date="2026-02-05"),
    Denial(claim_id="C009", denial_code="PR-119", denial_date="2026-02-15"),
    Denial(claim_id="C009", denial_code="CO-11",  denial_date="2026-02-15"),
    Denial(claim_id="C013", denial_code="CO-4",   denial_date="2026-02-24"),
    Denial(claim_id="C016", denial_code="PR-204", denial_date="2026-03-04"),
    Denial(claim_id="C022", denial_code="CO-16",  denial_date="2026-03-19"),
]

# ── EOBs (for PAID claims) ────────────────────────────────────────────────────
EOBS = [
    EOB(eob_id="E002", claim_id="C002", payer_id="CIGNA",    adjudication_date="2026-01-26", allowed_amount=171.00, paid_amount=136.80, patient_responsibility=34.20),
    EOB(eob_id="E003", claim_id="C003", payer_id="DELTA",    adjudication_date="2026-01-29", allowed_amount=138.00, paid_amount=110.40, patient_responsibility=27.60),
    EOB(eob_id="E004", claim_id="C004", payer_id="METLIFE",  adjudication_date="2026-02-01", allowed_amount=114.00, paid_amount=91.20,  patient_responsibility=22.80),
    EOB(eob_id="E007", claim_id="C007", payer_id="CIGNA",    adjudication_date="2026-02-08", allowed_amount=712.50, paid_amount=570.00, patient_responsibility=142.50),
    EOB(eob_id="E010", claim_id="C010", payer_id="GUARDIAN", adjudication_date="2026-02-17", allowed_amount=175.75, paid_amount=140.60, patient_responsibility=35.15),
    EOB(eob_id="E014", claim_id="C014", payer_id="METLIFE",  adjudication_date="2026-02-26", allowed_amount=845.50, paid_amount=676.40, patient_responsibility=169.10),
    EOB(eob_id="E017", claim_id="C017", payer_id="CIGNA",    adjudication_date="2026-03-04", allowed_amount=90.25,  paid_amount=72.20,  patient_responsibility=18.05),
    EOB(eob_id="E020", claim_id="C020", payer_id="GUARDIAN", adjudication_date="2026-03-14", allowed_amount=199.50, paid_amount=159.60, patient_responsibility=39.90),
    EOB(eob_id="E025", claim_id="C025", payer_id="DELTA",    adjudication_date="2026-03-26", allowed_amount=232.75, paid_amount=186.20, patient_responsibility=46.55),
]

# ── Resubmissions ─────────────────────────────────────────────────────────────
RESUBMISSIONS = [
    Resubmission(
        resubmission_id="RS001", original_claim_id="C008", corrected_claim_id="C008-R1",
        changes_made=["Added modifier D4341-XT", "Corrected tooth numbering"],
        submission_date="2026-02-10", outcome=ClaimStatus.PAID, turnaround_days=18,
    ),
    Resubmission(
        resubmission_id="RS002", original_claim_id="C015", corrected_claim_id="C015-R1",
        changes_made=["Reattached X-ray documentation", "Added clinical narrative"],
        submission_date="2026-03-01", outcome=ClaimStatus.PAID, turnaround_days=12,
    ),
    Resubmission(
        resubmission_id="RS003", original_claim_id="C019", corrected_claim_id="C019-R1",
        changes_made=["Corrected procedure code from D7140 to D7210"],
        submission_date="2026-03-10", outcome=ClaimStatus.DENIED, turnaround_days=21,
    ),
    Resubmission(
        resubmission_id="RS004", original_claim_id="C024", corrected_claim_id="C024-R1",
        changes_made=["Added pre-authorization number", "Updated patient date of birth"],
        submission_date="2026-03-22", outcome=ClaimStatus.PAID, turnaround_days=15,
    ),
    Resubmission(
        resubmission_id="RS005", original_claim_id="C001", corrected_claim_id="C001-R1",
        changes_made=["Attached clinical notes for D4341", "Added periodontal charting"],
        submission_date="2026-02-05", outcome=ClaimStatus.PAID, turnaround_days=22,
    ),
]

# ── RESOLVED_BY edges ─────────────────────────────────────────────────────────
RESOLUTION_PATHS = [
    ("PR-96",  "AETNA",    "Attach clinical notes and periodontal charting and resubmit",       0.78),
    ("CO-45",  "DELTA",    "Appeal with contracted fee schedule documentation",                  0.65),
    ("CO-45",  "AETNA",    "Write off balance — below appeal threshold",                         0.0),
    ("CO-97",  "AETNA",    "Unbundle procedure codes and resubmit separately",                   0.82),
    ("PR-119", "METLIFE",  "File secondary claim to patient responsibility",                     0.90),
    ("CO-4",   "DELTA",    "Remove invalid modifier and resubmit",                               0.88),
    ("CO-16",  "CIGNA",    "Correct billing information and resubmit within 30 days",            0.95),
    ("PR-204", "AETNA",    "Verify plan coverage and appeal with benefit booklet reference",     0.40),
    ("CO-11",  "METLIFE",  "Update ICD-10 diagnosis code to match procedure and resubmit",      0.72),
]


async def main() -> None:
    driver = await get_driver()
    db = settings.neo4j_database

    print("Applying schema constraints and indexes...")
    await apply_constraints(driver, db)
    await apply_indexes(driver, db)

    print(f"Seeding {len(PAYERS)} payers...")
    for p in PAYERS:
        await payer_node.upsert(driver, db, p)

    print(f"Seeding {len(DENIAL_CODES)} denial codes (with embeddings)...")
    dc_texts = [denial_text(dc.model_dump()) for dc in DENIAL_CODES]
    dc_embeddings = await embed_batch(dc_texts)
    for dc, emb in zip(DENIAL_CODES, dc_embeddings):
        await dc_node.upsert(driver, db, dc, embedding=emb)

    print(f"Seeding {len(CLAIMS)} claims (with embeddings)...")
    claim_texts = [claim_text(c.model_dump()) for c in CLAIMS]
    claim_embeddings = await embed_batch(claim_texts)
    for claim, emb in zip(CLAIMS, claim_embeddings):
        # Use upsert directly to pass pre-computed embedding (avoids re-calling OpenAI)
        from src.graph.nodes.claim import upsert as claim_upsert
        await claim_upsert(driver, db, claim, embedding=emb)
        await payer_node.upsert_stub(driver, db, claim.payer_id)

    print(f"Seeding {len(DENIALS)} denials...")
    for denial in DENIALS:
        await graph_builder.ingest_denial(driver, db, denial)

    print(f"Seeding {len(EOBS)} EOBs...")
    for eob in EOBS:
        await graph_builder.ingest_eob(driver, db, eob)

    print(f"Seeding {len(RESUBMISSIONS)} resubmissions...")
    for resub in RESUBMISSIONS:
        await graph_builder.ingest_resubmission(driver, db, resub)

    print(f"Creating {len(RESOLUTION_PATHS)} RESOLVED_BY edges...")
    for code, payer_id, action, success_rate in RESOLUTION_PATHS:
        await resolved_by_edge.create(driver, db, code, action, payer_id, success_rate)

    print("✓ Seed complete. Graph is ready.")
    await close_driver()


if __name__ == "__main__":
    asyncio.run(main())
