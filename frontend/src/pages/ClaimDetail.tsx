import { useParams, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { ArrowLeft, CheckCircle, XCircle, RefreshCw, FileText, DollarSign } from 'lucide-react'
import { fetchClaim } from '../api/client'
import StatusBadge from '../components/StatusBadge'
import type { ClaimDetail as ClaimDetailType } from '../types'
import clsx from 'clsx'

type TimelineEvent = {
  type: 'submitted' | 'denied' | 'resubmitted' | 'paid' | 'eob'
  date: string
  label: string
  detail?: string
}

function buildTimeline(claim: ClaimDetailType): TimelineEvent[] {
  const events: TimelineEvent[] = []

  events.push({
    type: 'submitted',
    date: claim.submission_date,
    label: 'Claim Submitted',
    detail: `$${claim.billed_amount.toFixed(2)} billed to ${claim.payer_name ?? claim.payer_id}`,
  })

  for (const d of claim.denials ?? []) {
    events.push({
      type: 'denied',
      date: d.denial_date,
      label: `Denied — ${d.code}`,
      detail: d.description,
    })
  }

  for (const r of claim.resubmissions ?? []) {
    events.push({
      type: 'resubmitted',
      date: r.submission_date,
      label: `Resubmitted`,
      detail: (r.changes_made ?? []).join(', '),
    })
    if (r.outcome && r.outcome !== 'resubmitted') {
      events.push({
        type: r.outcome === 'paid' ? 'paid' : 'denied',
        date: r.submission_date,
        label: `Resubmission ${r.outcome === 'paid' ? 'Accepted' : 'Denied Again'}`,
        detail: r.turnaround_days ? `${r.turnaround_days} days turnaround` : undefined,
      })
    }
  }

  for (const e of claim.eobs ?? []) {
    events.push({
      type: 'eob',
      date: e.adjudication_date,
      label: 'EOB Received',
      detail: `$${e.paid_amount?.toFixed(2)} paid | $${e.patient_responsibility?.toFixed(2)} patient resp.`,
    })
  }

  return events.sort((a, b) => a.date.localeCompare(b.date))
}

const TIMELINE_ICON: Record<string, React.ReactNode> = {
  submitted:   <FileText size={16} className="text-blue-600" />,
  denied:      <XCircle size={16} className="text-red-600" />,
  resubmitted: <RefreshCw size={16} className="text-orange-500" />,
  paid:        <CheckCircle size={16} className="text-green-600" />,
  eob:         <DollarSign size={16} className="text-purple-600" />,
}

const TIMELINE_DOT: Record<string, string> = {
  submitted:   'bg-blue-500',
  denied:      'bg-red-500',
  resubmitted: 'bg-orange-500',
  paid:        'bg-green-500',
  eob:         'bg-purple-500',
}

export default function ClaimDetail() {
  const { claimId } = useParams<{ claimId: string }>()
  const navigate = useNavigate()

  const { data: claim, isLoading } = useQuery({
    queryKey: ['claim', claimId],
    queryFn: () => fetchClaim(claimId!),
    enabled: !!claimId,
  })

  if (isLoading) return <div className="text-gray-400 text-sm p-6">Loading claim...</div>
  if (!claim || !claim.claim_id) return (
    <div className="p-6">
      <p className="text-red-500">Claim not found.</p>
      <button onClick={() => navigate('/claims')} className="text-blue-600 text-sm mt-2">← Back</button>
    </div>
  )

  const timeline = buildTimeline(claim)

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="flex items-center gap-3">
        <button onClick={() => navigate('/claims')} className="p-2 rounded-lg hover:bg-gray-100">
          <ArrowLeft size={18} className="text-gray-600" />
        </button>
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Claim {claim.claim_id}</h1>
          <p className="text-gray-500 text-sm mt-0.5">
            Patient {claim.patient_id ?? '—'} · Submitted {claim.submission_date}
          </p>
        </div>
      </div>

      {/* Header Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-white rounded-xl p-4 shadow-sm border border-gray-100">
          <p className="text-xs text-gray-400">Status</p>
          <div className="mt-1"><StatusBadge status={claim.status} /></div>
        </div>
        <div className="bg-white rounded-xl p-4 shadow-sm border border-gray-100">
          <p className="text-xs text-gray-400">Payer</p>
          <p className="text-sm font-semibold text-gray-900 mt-1">{claim.payer_name ?? claim.payer_id}</p>
        </div>
        <div className="bg-white rounded-xl p-4 shadow-sm border border-gray-100">
          <p className="text-xs text-gray-400">Billed Amount</p>
          <p className="text-sm font-semibold text-gray-900 mt-1">${claim.billed_amount?.toFixed(2)}</p>
        </div>
        <div className="bg-white rounded-xl p-4 shadow-sm border border-gray-100">
          <p className="text-xs text-gray-400">Procedure Code(s)</p>
          <div className="flex flex-wrap gap-1 mt-1">
            {(claim.procedure_codes ?? []).map(c => (
              <span key={c} className="bg-blue-50 text-blue-700 text-xs px-1.5 py-0.5 rounded font-mono">{c}</span>
            ))}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Timeline */}
        <div className="bg-white rounded-xl p-5 shadow-sm border border-gray-100">
          <h2 className="text-sm font-semibold text-gray-700 mb-4">Claim Timeline</h2>
          <div className="relative">
            <div className="absolute left-3.5 top-4 bottom-4 w-px bg-gray-100" />
            <div className="space-y-4">
              {timeline.map((event, i) => (
                <div key={i} className="flex gap-4 relative">
                  <div className={clsx('w-7 h-7 rounded-full flex items-center justify-center shrink-0 z-10 bg-white border-2', {
                    'border-blue-400': event.type === 'submitted',
                    'border-red-400': event.type === 'denied',
                    'border-orange-400': event.type === 'resubmitted',
                    'border-green-400': event.type === 'paid',
                    'border-purple-400': event.type === 'eob',
                  })}>
                    {TIMELINE_ICON[event.type]}
                  </div>
                  <div className="pb-2">
                    <p className="text-sm font-medium text-gray-800">{event.label}</p>
                    <p className="text-xs text-gray-400">{event.date}</p>
                    {event.detail && <p className="text-xs text-gray-500 mt-0.5">{event.detail}</p>}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="space-y-4">
          {/* Denial Details */}
          {(claim.denials ?? []).length > 0 && (
            <div className="bg-white rounded-xl p-5 shadow-sm border border-red-50">
              <h2 className="text-sm font-semibold text-red-700 mb-3">Denial Details</h2>
              <div className="space-y-3">
                {claim.denials.map((d) => (
                  <div key={d.code} className="bg-red-50 rounded-lg p-3">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="bg-red-100 text-red-800 text-xs font-bold px-2 py-0.5 rounded">{d.code}</span>
                      <span className="text-xs text-gray-500">{d.denial_date}</span>
                    </div>
                    <p className="text-sm text-gray-700">{d.description}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Resolution Paths */}
          {(claim.resolutions ?? []).length > 0 && (
            <div className="bg-white rounded-xl p-5 shadow-sm border border-green-50">
              <h2 className="text-sm font-semibold text-green-700 mb-3">Recommended Resolution Paths</h2>
              <div className="space-y-3">
                {claim.resolutions.map((r, i) => (
                  <div key={i} className="border border-gray-100 rounded-lg p-3">
                    <p className="text-sm text-gray-800">{r.action}</p>
                    <div className="flex items-center justify-between mt-2">
                      <span className="text-xs text-gray-400">{r.payer}</span>
                      <div className="flex items-center gap-2">
                        <div className="w-16 h-1.5 bg-gray-100 rounded-full overflow-hidden">
                          <div
                            className="h-full bg-green-400 rounded-full"
                            style={{ width: `${(r.success_rate ?? 0) * 100}%` }}
                          />
                        </div>
                        <span className="text-xs font-medium text-green-700">
                          {((r.success_rate ?? 0) * 100).toFixed(0)}%
                        </span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* EOB Summary */}
          {(claim.eobs ?? []).length > 0 && (
            <div className="bg-white rounded-xl p-5 shadow-sm border border-purple-50">
              <h2 className="text-sm font-semibold text-purple-700 mb-3">EOB Summary</h2>
              {claim.eobs.map((e) => (
                <div key={e.eob_id} className="grid grid-cols-3 gap-3 text-center">
                  <div>
                    <p className="text-xs text-gray-400">Allowed</p>
                    <p className="text-sm font-semibold">${e.allowed_amount?.toFixed(2)}</p>
                  </div>
                  <div>
                    <p className="text-xs text-gray-400">Paid</p>
                    <p className="text-sm font-semibold text-green-600">${e.paid_amount?.toFixed(2)}</p>
                  </div>
                  <div>
                    <p className="text-xs text-gray-400">Patient Resp.</p>
                    <p className="text-sm font-semibold text-orange-600">${e.patient_responsibility?.toFixed(2)}</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* AI Assist Button */}
      <div className="bg-gradient-to-r from-blue-50 to-indigo-50 rounded-xl p-5 border border-blue-100 flex items-center justify-between">
        <div>
          <p className="text-sm font-semibold text-blue-900">Get AI-Powered Resolution Advice</p>
          <p className="text-xs text-blue-600 mt-0.5">Ask the AI assistant about this claim</p>
        </div>
        <button
          onClick={() => navigate(`/chat?q=Why was claim ${claim.claim_id} denied and how do I fix it?`)}
          className="bg-blue-600 text-white text-sm px-4 py-2 rounded-lg hover:bg-blue-700 transition-colors"
        >
          Ask AI →
        </button>
      </div>
    </div>
  )
}
