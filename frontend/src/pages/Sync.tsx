import { useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { RefreshCw, CheckCircle, XCircle, AlertCircle, Upload, ArrowUpRight } from 'lucide-react'
import { syncODClaims, writeBackStatus, getODSyncStatus, uploadEOB } from '../api/client'

export default function SyncPage() {
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [limit, setLimit] = useState(100)
  const [writeBackClaimId, setWriteBackClaimId] = useState('')
  const [writeBackStatus_, setWriteBackStatus_] = useState('paid')
  const [file, setFile] = useState<File | null>(null)
  const [uploadResult, setUploadResult] = useState<{ ingested: number; filename: string } | null>(null)

  const { data: syncStatus } = useQuery({
    queryKey: ['sync-status'],
    queryFn: getODSyncStatus,
    retry: false,
  })

  const syncMutation = useMutation({
    mutationFn: syncODClaims,
  })

  const writeBackMutation = useMutation({
    mutationFn: ({ claimId, status }: { claimId: string; status: string }) =>
      writeBackStatus(claimId, status),
  })

  const uploadMutation = useMutation({
    mutationFn: (f: File) => uploadEOB(f),
    onSuccess: (data) => setUploadResult(data),
  })

  const handleSync = () => {
    syncMutation.mutate({
      date_from: dateFrom || undefined,
      date_to: dateTo || undefined,
      limit,
    })
  }

  const handleWriteBack = () => {
    if (!writeBackClaimId) return
    writeBackMutation.mutate({ claimId: writeBackClaimId, status: writeBackStatus_ })
  }

  const handleUpload = () => {
    if (!file) return
    uploadMutation.mutate(file)
  }

  const odConnected = syncStatus?.open_dental === 'connected'
  const odNotConfigured = syncStatus?.open_dental === 'not_configured'

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Open Dental Sync</h1>
        <p className="text-gray-500 text-sm mt-1">Pull claims from Open Dental into the graph or push resolved statuses back.</p>
      </div>

      {/* Connection status */}
      <div className="bg-white rounded-xl border border-gray-200 p-4 flex items-center gap-3">
        {odNotConfigured ? (
          <AlertCircle className="text-yellow-500" size={20} />
        ) : odConnected ? (
          <CheckCircle className="text-green-500" size={20} />
        ) : (
          <XCircle className="text-red-500" size={20} />
        )}
        <div>
          <p className="font-medium text-sm text-gray-900">
            {odNotConfigured
              ? 'Open Dental not configured'
              : odConnected
              ? 'Open Dental connected'
              : 'Open Dental unreachable'}
          </p>
          {odNotConfigured && (
            <p className="text-xs text-gray-500">
              Set OPEN_DENTAL_DEVELOPER_KEY and OPEN_DENTAL_CUSTOMER_KEY in .env to enable sync.
            </p>
          )}
        </div>
      </div>

      {/* Pull claims */}
      <div className="bg-white rounded-xl border border-gray-200 p-5 space-y-4">
        <h2 className="font-semibold text-gray-800 flex items-center gap-2">
          <RefreshCw size={16} /> Pull Claims → Graph
        </h2>
        <div className="grid grid-cols-3 gap-3">
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Date From</label>
            <input
              type="date"
              value={dateFrom}
              onChange={e => setDateFrom(e.target.value)}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Date To</label>
            <input
              type="date"
              value={dateTo}
              onChange={e => setDateTo(e.target.value)}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Max Claims</label>
            <input
              type="number"
              value={limit}
              onChange={e => setLimit(Number(e.target.value))}
              min={1}
              max={500}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm"
            />
          </div>
        </div>
        <button
          onClick={handleSync}
          disabled={syncMutation.isPending || odNotConfigured}
          className="flex items-center gap-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors"
        >
          <RefreshCw size={15} className={syncMutation.isPending ? 'animate-spin' : ''} />
          {syncMutation.isPending ? 'Syncing…' : 'Sync Claims'}
        </button>
        {syncMutation.isSuccess && (
          <div className="bg-green-50 border border-green-200 rounded-lg p-3 text-sm">
            <p className="text-green-800 font-medium">
              Synced {syncMutation.data.synced} claims · Skipped {syncMutation.data.skipped}
            </p>
            {syncMutation.data.errors.length > 0 && (
              <ul className="mt-1 text-red-600 text-xs space-y-0.5">
                {syncMutation.data.errors.slice(0, 5).map((e, i) => <li key={i}>{e}</li>)}
              </ul>
            )}
          </div>
        )}
        {syncMutation.isError && (
          <p className="text-red-600 text-sm">{(syncMutation.error as Error).message}</p>
        )}
      </div>

      {/* Write-back */}
      <div className="bg-white rounded-xl border border-gray-200 p-5 space-y-4">
        <h2 className="font-semibold text-gray-800 flex items-center gap-2">
          <ArrowUpRight size={16} /> Push Status → Open Dental
        </h2>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Claim ID</label>
            <input
              type="text"
              value={writeBackClaimId}
              onChange={e => setWriteBackClaimId(e.target.value)}
              placeholder="OD-12345"
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">New Status</label>
            <select
              value={writeBackStatus_}
              onChange={e => setWriteBackStatus_(e.target.value)}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm"
            >
              <option value="paid">Paid</option>
              <option value="adjudicated">Adjudicated</option>
              <option value="denied">Denied</option>
              <option value="submitted">Submitted</option>
              <option value="pending">Pending</option>
            </select>
          </div>
        </div>
        <button
          onClick={handleWriteBack}
          disabled={writeBackMutation.isPending || !writeBackClaimId || odNotConfigured}
          className="flex items-center gap-2 bg-slate-700 hover:bg-slate-800 disabled:opacity-50 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors"
        >
          <ArrowUpRight size={15} />
          {writeBackMutation.isPending ? 'Pushing…' : 'Write Back'}
        </button>
        {writeBackMutation.isSuccess && (
          <p className="text-green-700 text-sm font-medium">Status updated in Open Dental.</p>
        )}
        {writeBackMutation.isError && (
          <p className="text-red-600 text-sm">{(writeBackMutation.error as Error).message}</p>
        )}
      </div>

      {/* EOB / 835 upload */}
      <div className="bg-white rounded-xl border border-gray-200 p-5 space-y-4">
        <h2 className="font-semibold text-gray-800 flex items-center gap-2">
          <Upload size={16} /> Upload 835 EDI Remittance File
        </h2>
        <p className="text-xs text-gray-500">Upload an X12 835 file to parse denial codes and EOBs directly into the graph.</p>
        <div className="flex gap-3 items-center">
          <input
            type="file"
            accept=".edi,.835,.txt"
            onChange={e => setFile(e.target.files?.[0] ?? null)}
            className="text-sm text-gray-600 file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border file:border-gray-300 file:text-xs file:bg-gray-50 file:text-gray-700"
          />
          <button
            onClick={handleUpload}
            disabled={!file || uploadMutation.isPending}
            className="flex items-center gap-2 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors"
          >
            <Upload size={15} className={uploadMutation.isPending ? 'animate-pulse' : ''} />
            {uploadMutation.isPending ? 'Parsing…' : 'Upload & Parse'}
          </button>
        </div>
        {uploadResult && (
          <div className="bg-green-50 border border-green-200 rounded-lg p-3 text-sm">
            <p className="text-green-800 font-medium">
              Ingested {uploadResult.ingested} EOBs from {uploadResult.filename}
            </p>
          </div>
        )}
        {uploadMutation.isError && (
          <p className="text-red-600 text-sm">{(uploadMutation.error as Error).message}</p>
        )}
      </div>
    </div>
  )
}
