export type ClaimStatus =
  | 'submitted'
  | 'pending'
  | 'adjudicated'
  | 'denied'
  | 'resubmitted'
  | 'paid'
  | 'written_off'

export interface Claim {
  claim_id: string
  procedure_codes: string[]
  billed_amount: number
  submission_date: string
  status: ClaimStatus
  payer_id: string
  payer_name?: string | null
  denial_codes?: string[]
  patient_id?: string | null
  provider_id?: string | null
}

export interface ClaimDetail extends Claim {
  denials: DenialInfo[]
  resolutions: ResolutionPath[]
  resubmissions: ResubmissionInfo[]
  eobs: EOBInfo[]
}

export interface DenialInfo {
  code: string
  description: string
  denial_date: string
}

export interface ResolutionPath {
  action: string
  payer: string
  success_rate: number
}

export interface ResubmissionInfo {
  resubmission_id: string
  outcome: ClaimStatus | null
  turnaround_days: number | null
  changes_made: string[]
  submission_date: string
}

export interface EOBInfo {
  eob_id: string
  paid_amount: number
  allowed_amount: number
  patient_responsibility: number
  adjudication_date: string
}

export interface ClaimListResponse {
  claims: Claim[]
  total: number
}

export interface StatsResponse {
  total_claims: number
  status_breakdown: Partial<Record<ClaimStatus, number>>
  total_billed: number
  total_paid: number
  denial_rate: number
  denied_count: number
  top_denial_codes: Array<{ code: string; description: string; occurrences: number }>
  resubmission_success_rate: number
  resubmission_total: number
  avg_days_to_pay_by_payer: Array<{ payer_name: string; avg_days: number }>
  at_risk_count: number
}

export interface ClaimCreatePayload {
  claim_id?: string
  procedure_codes: string[]
  billed_amount: number
  submission_date: string
  payer_id: string
  patient_id?: string
  provider_id?: string
}

export interface ADACode {
  code: string
  description: string
  category: string
}
