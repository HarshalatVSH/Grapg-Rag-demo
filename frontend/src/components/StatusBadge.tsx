import type { ClaimStatus } from '../types'
import clsx from 'clsx'

const STYLES: Record<ClaimStatus, string> = {
  submitted:   'bg-blue-100 text-blue-800',
  pending:     'bg-yellow-100 text-yellow-800',
  adjudicated: 'bg-purple-100 text-purple-800',
  denied:      'bg-red-100 text-red-800',
  resubmitted: 'bg-orange-100 text-orange-800',
  paid:        'bg-green-100 text-green-800',
  written_off: 'bg-gray-100 text-gray-600',
}

export default function StatusBadge({ status }: { status: string }) {
  const style = STYLES[status as ClaimStatus] ?? 'bg-gray-100 text-gray-600'
  return (
    <span className={clsx('inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium capitalize', style)}>
      {status.replace('_', ' ')}
    </span>
  )
}
