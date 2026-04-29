# Graph Schema

## Nodes

| Label | Key Properties |
|---|---|
| `Claim` | `claim_id`, `procedure_codes[]`, `billed_amount`, `submission_date`, `status`, `payer_id` |
| `Payer` | `payer_id`, `name`, `npi`, `average_days_to_pay` |
| `DenialCode` | `code` (e.g. `CO-45`, `PR-96`), `code_type` (CARC/RARC), `description` |
| `EOB` | `eob_id`, `claim_id`, `adjudication_date`, `allowed_amount`, `paid_amount`, `patient_responsibility` |
| `Resubmission` | `resubmission_id`, `original_claim_id`, `corrected_claim_id`, `submission_date`, `outcome`, `turnaround_days` |

## Edges

| Relationship | From → To | Properties |
|---|---|---|
| `DENIED_WITH` | `Claim → DenialCode` | `denial_date` |
| `RESOLVED_BY` | `DenialCode → Payer` | `action`, `success_rate` |
| `RESUBMITTED_AS` | `Claim → Resubmission` | — |
| `HAS_EOB` | `Claim → EOB` | — |

## Constraints

Uniqueness constraints are defined in `src/graph/schema/constraints.py`.
Apply with: `make migrate`

## Indexes

Range indexes on `Claim.status`, `Claim.submission_date`, and `DenialCode.code_type`.
