import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { Search, ChevronLeft, ChevronRight } from 'lucide-react'
import { fetchClaims } from '../api/client'
import StatusBadge from '../components/StatusBadge'
import { PAYERS } from '../constants/adaCodes'

const STATUSES = ['submitted', 'pending', 'denied', 'resubmitted', 'paid', 'written_off']
const PAGE_SIZE = 15

export default function Claims() {
  const navigate = useNavigate()
  const [status, setStatus] = useState('')
  const [payerId, setPayerId] = useState('')
  const [procedureCode, setProcedureCode] = useState('')
  const [page, setPage] = useState(0)

  const { data, isLoading } = useQuery({
    queryKey: ['claims', status, payerId, procedureCode, page],
    queryFn: () =>
      fetchClaims({
        status: status || undefined,
        payer_id: payerId || undefined,
        procedure_code: procedureCode || undefined,
        limit: PAGE_SIZE,
        offset: page * PAGE_SIZE,
      }),
  })

  const totalPages = Math.ceil((data?.total ?? 0) / PAGE_SIZE)

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Claims</h1>
          <p className="text-gray-500 text-sm mt-1">
            {data?.total ?? 0} total claims
          </p>
        </div>
        <button
          onClick={() => navigate('/submit')}
          className="bg-blue-600 text-white text-sm px-4 py-2 rounded-lg hover:bg-blue-700 transition-colors"
        >
          + Submit Claim
        </button>
      </div>

      {/* Filters */}
      <div className="bg-white rounded-xl p-4 shadow-sm border border-gray-100">
        <div className="flex flex-wrap gap-3">
          <select
            value={status}
            onChange={e => { setStatus(e.target.value); setPage(0) }}
            className="text-sm border border-gray-200 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="">All Statuses</option>
            {STATUSES.map(s => (
              <option key={s} value={s}>{s.replace('_', ' ')}</option>
            ))}
          </select>

          <select
            value={payerId}
            onChange={e => { setPayerId(e.target.value); setPage(0) }}
            className="text-sm border border-gray-200 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="">All Payers</option>
            {PAYERS.map(p => (
              <option key={p.id} value={p.id}>{p.name}</option>
            ))}
          </select>

          <div className="relative">
            <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
            <input
              type="text"
              placeholder="Procedure code (e.g. D4341)"
              value={procedureCode}
              onChange={e => { setProcedureCode(e.target.value.toUpperCase()); setPage(0) }}
              className="text-sm border border-gray-200 rounded-lg pl-8 pr-3 py-2 w-52 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
        </div>
      </div>

      {/* Table */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-gray-50 border-b border-gray-100">
              <tr>
                <th className="text-left text-xs text-gray-500 font-medium px-4 py-3">Claim ID</th>
                <th className="text-left text-xs text-gray-500 font-medium px-4 py-3">Payer</th>
                <th className="text-left text-xs text-gray-500 font-medium px-4 py-3">Procedure Code(s)</th>
                <th className="text-right text-xs text-gray-500 font-medium px-4 py-3">Billed</th>
                <th className="text-left text-xs text-gray-500 font-medium px-4 py-3">Status</th>
                <th className="text-left text-xs text-gray-500 font-medium px-4 py-3">Denial Codes</th>
                <th className="text-left text-xs text-gray-500 font-medium px-4 py-3">Date</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-50">
              {isLoading ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-gray-400 text-sm">
                    Loading claims...
                  </td>
                </tr>
              ) : data?.claims.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-gray-400 text-sm">
                    No claims found
                  </td>
                </tr>
              ) : (
                data?.claims.map(claim => (
                  <tr
                    key={claim.claim_id}
                    onClick={() => navigate(`/claims/${claim.claim_id}`)}
                    className="hover:bg-gray-50 cursor-pointer transition-colors"
                  >
                    <td className="px-4 py-3 font-medium text-blue-600">{claim.claim_id}</td>
                    <td className="px-4 py-3 text-gray-700">{claim.payer_name ?? claim.payer_id}</td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap gap-1">
                        {claim.procedure_codes.map(code => (
                          <span key={code} className="bg-blue-50 text-blue-700 text-xs px-1.5 py-0.5 rounded font-mono">
                            {code}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td className="px-4 py-3 text-right font-medium">${claim.billed_amount.toFixed(2)}</td>
                    <td className="px-4 py-3"><StatusBadge status={claim.status} /></td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap gap-1">
                        {(claim.denial_codes ?? []).map(code => (
                          <span key={code} className="bg-red-50 text-red-700 text-xs px-1.5 py-0.5 rounded font-mono">
                            {code}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td className="px-4 py-3 text-gray-500">{claim.submission_date}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="flex items-center justify-between px-4 py-3 border-t border-gray-100">
            <p className="text-xs text-gray-500">
              Showing {page * PAGE_SIZE + 1}–{Math.min((page + 1) * PAGE_SIZE, data?.total ?? 0)} of {data?.total ?? 0}
            </p>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setPage(p => Math.max(0, p - 1))}
                disabled={page === 0}
                className="p-1.5 rounded border border-gray-200 disabled:opacity-40 hover:bg-gray-50"
              >
                <ChevronLeft size={14} />
              </button>
              <span className="text-xs text-gray-500">Page {page + 1} of {totalPages}</span>
              <button
                onClick={() => setPage(p => Math.min(totalPages - 1, p + 1))}
                disabled={page >= totalPages - 1}
                className="p-1.5 rounded border border-gray-200 disabled:opacity-40 hover:bg-gray-50"
              >
                <ChevronRight size={14} />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
