import axios from 'axios'
import type { Claim, ClaimDetail, ClaimListResponse, StatsResponse, ClaimCreatePayload } from '../types'

const api = axios.create({
  baseURL: 'http://localhost:8000',
  headers: { 'Content-Type': 'application/json' },
})

// Attach Clerk JWT on every request when Clerk is loaded
api.interceptors.request.use(async (config) => {
  try {
    // window.__clerk_frontend_api is set by ClerkProvider when available
    const clerk = (window as any).Clerk
    if (clerk?.session) {
      const token = await clerk.session.getToken()
      if (token) config.headers.Authorization = `Bearer ${token}`
    }
  } catch {
    // Clerk not loaded or dev mode — proceed without token
  }
  return config
})

// ── Claims ───────────────────────────────────────────────────────────────────

export const fetchStats = () =>
  api.get<StatsResponse>('/stats').then(r => r.data)

export const fetchClaims = (params?: {
  status?: string
  payer_id?: string
  procedure_code?: string
  date_from?: string
  date_to?: string
  limit?: number
  offset?: number
}) => api.get<ClaimListResponse>('/claims', { params }).then(r => r.data)

export const fetchClaim = (claimId: string) =>
  api.get<ClaimDetail>(`/claims/${claimId}`).then(r => r.data)

export const createClaim = (data: ClaimCreatePayload) =>
  api.post<Claim>('/claims', data).then(r => r.data)

// ── RAG ──────────────────────────────────────────────────────────────────────

export const ragQuery = (question: string) =>
  api.post<{ answer: string; blocked: boolean }>('/rag/query', { question }).then(r => r.data)

// ── Open Dental Sync ─────────────────────────────────────────────────────────

export const getODSyncStatus = () =>
  api.get<{ open_dental: string; detail?: string }>('/sync/status').then(r => r.data)

export const syncODClaims = (body: {
  date_from?: string
  date_to?: string
  limit?: number
}) =>
  api.post<{ synced: number; skipped: number; errors: string[] }>(
    '/sync/open-dental/claims', body,
  ).then(r => r.data)

export const writeBackStatus = (claimId: string, status: string) =>
  api.post<{ written_back: boolean }>('/sync/open-dental/status', {
    claim_id: claimId,
    status,
  }).then(r => r.data)

// ── EOB Upload ───────────────────────────────────────────────────────────────

export const uploadEOB = (file: File) => {
  const form = new FormData()
  form.append('file', file)
  return api.post<{ filename: string; status: string; ingested: number }>(
    '/eob/upload', form,
    { headers: { 'Content-Type': 'multipart/form-data' } },
  ).then(r => r.data)
}

// ── Audit Log ────────────────────────────────────────────────────────────────

export const fetchAuditLog = (params?: {
  user_id?: string
  resource_type?: string
  action?: string
  limit?: number
  offset?: number
}) =>
  api.get<Record<string, string>[]>('/audit', { params }).then(r => r.data)
