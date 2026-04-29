import { useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'
import { TrendingDown, DollarSign, AlertCircle, CheckCircle, RefreshCw, Clock } from 'lucide-react'
import { fetchStats, fetchClaims } from '../api/client'
import StatusBadge from '../components/StatusBadge'

const STATUS_COLORS: Record<string, string> = {
  paid:        '#10b981',
  denied:      '#ef4444',
  submitted:   '#3b82f6',
  resubmitted: '#f97316',
  written_off: '#9ca3af',
  pending:     '#eab308',
}

function KPICard({ icon: Icon, label, value, sub, color }: {
  icon: React.ElementType; label: string; value: string | number; sub?: string; color: string
}) {
  return (
    <div className="bg-white rounded-xl p-5 shadow-sm border border-gray-100">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-gray-500">{label}</p>
          <p className="text-2xl font-bold text-gray-900 mt-1">{value}</p>
          {sub && <p className="text-xs text-gray-400 mt-1">{sub}</p>}
        </div>
        <div className={`p-2.5 rounded-lg ${color}`}>
          <Icon size={20} className="text-white" />
        </div>
      </div>
    </div>
  )
}

export default function Dashboard() {
  const navigate = useNavigate()
  const { data: stats, isLoading: statsLoading } = useQuery({
    queryKey: ['stats'],
    queryFn: fetchStats,
  })
  const { data: claimsData, isLoading: claimsLoading } = useQuery({
    queryKey: ['claims', 'recent'],
    queryFn: () => fetchClaims({ limit: 10 }),
  })

  if (statsLoading) return <div className="text-gray-500 text-sm">Loading dashboard...</div>

  const statusChartData = Object.entries(stats?.status_breakdown ?? {}).map(([status, count]) => ({
    status: status.replace('_', ' '),
    rawStatus: status,
    count,
  }))

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="text-gray-500 text-sm mt-1">Billing & AR Recovery Overview</p>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <KPICard
          icon={FileIcon}
          label="Total Claims"
          value={stats?.total_claims ?? 0}
          sub={`${stats?.at_risk_count ?? 0} at risk`}
          color="bg-blue-500"
        />
        <KPICard
          icon={DollarSign}
          label="Total Billed"
          value={`$${(stats?.total_billed ?? 0).toLocaleString('en-US', { minimumFractionDigits: 2 })}`}
          sub={`$${(stats?.total_paid ?? 0).toLocaleString('en-US', { minimumFractionDigits: 2 })} paid`}
          color="bg-green-500"
        />
        <KPICard
          icon={TrendingDown}
          label="Denial Rate"
          value={`${((stats?.denial_rate ?? 0) * 100).toFixed(1)}%`}
          sub={`${stats?.denied_count ?? 0} denied claims`}
          color="bg-red-500"
        />
        <KPICard
          icon={RefreshCw}
          label="Resubmission Success"
          value={`${((stats?.resubmission_success_rate ?? 0) * 100).toFixed(0)}%`}
          sub={`of ${stats?.resubmission_total ?? 0} resubmissions`}
          color="bg-purple-500"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Status Breakdown Chart */}
        <div className="bg-white rounded-xl p-5 shadow-sm border border-gray-100 lg:col-span-2">
          <h2 className="text-sm font-semibold text-gray-700 mb-4">Claims by Status</h2>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={statusChartData} barSize={36}>
              <XAxis dataKey="status" tick={{ fontSize: 12 }} />
              <YAxis tick={{ fontSize: 12 }} />
              <Tooltip />
              <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                {statusChartData.map((entry) => (
                  <Cell key={entry.rawStatus} fill={STATUS_COLORS[entry.rawStatus] ?? '#9ca3af'} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Top Denial Codes */}
        <div className="bg-white rounded-xl p-5 shadow-sm border border-gray-100">
          <h2 className="text-sm font-semibold text-gray-700 mb-4">Top Denial Codes</h2>
          <div className="space-y-3">
            {(stats?.top_denial_codes ?? []).map((d) => (
              <div key={d.code} className="flex items-center justify-between">
                <div className="flex-1 min-w-0">
                  <span className="inline-block bg-red-50 text-red-700 text-xs font-medium px-2 py-0.5 rounded mr-2">
                    {d.code}
                  </span>
                  <span className="text-xs text-gray-500 truncate">{d.description.slice(0, 35)}...</span>
                </div>
                <span className="text-sm font-semibold text-gray-900 ml-2">{d.occurrences}</span>
              </div>
            ))}
            {!stats?.top_denial_codes?.length && (
              <p className="text-xs text-gray-400">No denial data yet</p>
            )}
          </div>
        </div>
      </div>

      {/* Avg Days to Pay */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="bg-white rounded-xl p-5 shadow-sm border border-gray-100">
          <h2 className="text-sm font-semibold text-gray-700 mb-4 flex items-center gap-2">
            <Clock size={15} className="text-gray-400" /> Avg Days to Pay by Payer
          </h2>
          <div className="space-y-2">
            {(stats?.avg_days_to_pay_by_payer ?? []).map((p) => (
              <div key={p.payer_name} className="flex items-center justify-between text-sm">
                <span className="text-gray-600">{p.payer_name}</span>
                <span className={`font-semibold ${p.avg_days > 22 ? 'text-red-600' : 'text-green-600'}`}>
                  {p.avg_days}d
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* Recent Claims */}
        <div className="lg:col-span-2 bg-white rounded-xl p-5 shadow-sm border border-gray-100">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-semibold text-gray-700">Recent Claims</h2>
            <button
              onClick={() => navigate('/claims')}
              className="text-xs text-blue-600 hover:underline"
            >
              View all →
            </button>
          </div>
          {claimsLoading ? (
            <p className="text-xs text-gray-400">Loading...</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-gray-100">
                    <th className="text-left text-xs text-gray-400 font-medium pb-2">Claim</th>
                    <th className="text-left text-xs text-gray-400 font-medium pb-2">Payer</th>
                    <th className="text-left text-xs text-gray-400 font-medium pb-2">Code(s)</th>
                    <th className="text-right text-xs text-gray-400 font-medium pb-2">Amount</th>
                    <th className="text-left text-xs text-gray-400 font-medium pb-2 pl-3">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-50">
                  {claimsData?.claims.map((c) => (
                    <tr
                      key={c.claim_id}
                      className="hover:bg-gray-50 cursor-pointer"
                      onClick={() => navigate(`/claims/${c.claim_id}`)}
                    >
                      <td className="py-2 font-medium text-blue-600">{c.claim_id}</td>
                      <td className="py-2 text-gray-600">{c.payer_name ?? c.payer_id}</td>
                      <td className="py-2 text-gray-500">{c.procedure_codes.join(', ')}</td>
                      <td className="py-2 text-right font-medium">${c.billed_amount.toFixed(2)}</td>
                      <td className="py-2 pl-3"><StatusBadge status={c.status} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

function FileIcon({ size, className }: { size: number; className?: string }) {
  return (
    <svg xmlns="http://www.w3.org/2000/svg" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className}>
      <path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/>
      <polyline points="14 2 14 8 20 8"/>
    </svg>
  )
}
