import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useMutation } from '@tanstack/react-query'
import { CheckCircle, X, Search } from 'lucide-react'
import { createClaim } from '../api/client'
import { ADA_CODES, PAYERS } from '../constants/adaCodes'

export default function SubmitClaim() {
  const navigate = useNavigate()
  const [form, setForm] = useState({
    claim_id: '',
    payer_id: '',
    billed_amount: '',
    submission_date: new Date().toISOString().split('T')[0],
    patient_id: '',
    provider_id: '',
  })
  const [selectedCodes, setSelectedCodes] = useState<string[]>([])
  const [codeSearch, setCodeSearch] = useState('')
  const [showCodeDropdown, setShowCodeDropdown] = useState(false)
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [submitted, setSubmitted] = useState<{ claim_id: string } | null>(null)

  const mutation = useMutation({
    mutationFn: createClaim,
    onSuccess: (data) => {
      setSubmitted({ claim_id: data.claim_id })
    },
    onError: () => {
      setErrors({ submit: 'Failed to submit claim. Is the API running?' })
    },
  })

  const filteredCodes = ADA_CODES.filter(
    c =>
      c.code.toLowerCase().includes(codeSearch.toLowerCase()) ||
      c.description.toLowerCase().includes(codeSearch.toLowerCase()) ||
      c.category.toLowerCase().includes(codeSearch.toLowerCase())
  ).slice(0, 12)

  const addCode = (code: string) => {
    if (!selectedCodes.includes(code)) {
      setSelectedCodes(prev => [...prev, code])
    }
    setCodeSearch('')
    setShowCodeDropdown(false)
  }

  const removeCode = (code: string) => {
    setSelectedCodes(prev => prev.filter(c => c !== code))
  }

  const validate = () => {
    const e: Record<string, string> = {}
    if (!form.payer_id) e.payer_id = 'Payer is required'
    if (selectedCodes.length === 0) e.procedure_codes = 'At least one procedure code is required'
    if (!form.billed_amount || parseFloat(form.billed_amount) <= 0) e.billed_amount = 'Enter a valid amount'
    if (!form.submission_date) e.submission_date = 'Date is required'
    setErrors(e)
    return Object.keys(e).length === 0
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!validate()) return
    mutation.mutate({
      claim_id: form.claim_id || undefined,
      payer_id: form.payer_id,
      procedure_codes: selectedCodes,
      billed_amount: parseFloat(form.billed_amount),
      submission_date: form.submission_date,
      patient_id: form.patient_id || undefined,
      provider_id: form.provider_id || undefined,
    })
  }

  if (submitted) {
    return (
      <div className="max-w-lg mx-auto mt-16 text-center">
        <div className="bg-white rounded-2xl p-8 shadow-sm border border-green-100">
          <CheckCircle size={48} className="text-green-500 mx-auto mb-4" />
          <h2 className="text-xl font-bold text-gray-900">Claim Submitted!</h2>
          <p className="text-gray-500 mt-2">Claim ID: <span className="font-mono font-bold text-blue-600">{submitted.claim_id}</span></p>
          <p className="text-sm text-gray-400 mt-1">Status: Submitted — awaiting adjudication</p>
          <div className="flex gap-3 mt-6 justify-center">
            <button
              onClick={() => navigate(`/claims/${submitted.claim_id}`)}
              className="bg-blue-600 text-white px-4 py-2 rounded-lg text-sm hover:bg-blue-700"
            >
              View Claim
            </button>
            <button
              onClick={() => { setSubmitted(null); setSelectedCodes([]); setForm({ claim_id: '', payer_id: '', billed_amount: '', submission_date: new Date().toISOString().split('T')[0], patient_id: '', provider_id: '' }) }}
              className="border border-gray-200 px-4 py-2 rounded-lg text-sm hover:bg-gray-50"
            >
              Submit Another
            </button>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="max-w-2xl">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Submit Claim</h1>
        <p className="text-gray-500 text-sm mt-1">Enter claim details to submit to the graph</p>
      </div>

      <form onSubmit={handleSubmit} className="bg-white rounded-xl shadow-sm border border-gray-100 p-6 space-y-5">

        {/* Payer */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Payer <span className="text-red-500">*</span></label>
          <select
            value={form.payer_id}
            onChange={e => setForm(f => ({ ...f, payer_id: e.target.value }))}
            className="w-full border border-gray-200 rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="">Select insurance payer</option>
            {PAYERS.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
          {errors.payer_id && <p className="text-red-500 text-xs mt-1">{errors.payer_id}</p>}
        </div>

        {/* Procedure Codes */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Procedure Code(s) <span className="text-red-500">*</span></label>
          <div className="flex flex-wrap gap-2 mb-2">
            {selectedCodes.map(code => {
              const info = ADA_CODES.find(c => c.code === code)
              return (
                <span key={code} className="inline-flex items-center gap-1 bg-blue-50 text-blue-800 text-xs px-2.5 py-1 rounded-full font-medium">
                  <span className="font-mono">{code}</span>
                  <span className="text-blue-500">{info?.description.slice(0, 25)}...</span>
                  <button type="button" onClick={() => removeCode(code)} className="ml-1 text-blue-400 hover:text-blue-700">
                    <X size={12} />
                  </button>
                </span>
              )
            })}
          </div>
          <div className="relative">
            <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
            <input
              type="text"
              placeholder="Search procedure codes (e.g. D4341 or prophylaxis)"
              value={codeSearch}
              onChange={e => { setCodeSearch(e.target.value); setShowCodeDropdown(true) }}
              onFocus={() => setShowCodeDropdown(true)}
              className="w-full border border-gray-200 rounded-lg pl-8 pr-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            {showCodeDropdown && codeSearch && (
              <div className="absolute z-20 w-full mt-1 bg-white border border-gray-200 rounded-lg shadow-lg max-h-56 overflow-y-auto">
                {filteredCodes.length === 0 ? (
                  <div className="px-3 py-2 text-xs text-gray-400">No codes found</div>
                ) : (
                  filteredCodes.map(c => (
                    <button
                      key={c.code}
                      type="button"
                      onMouseDown={() => addCode(c.code)}
                      className="w-full text-left px-3 py-2 hover:bg-blue-50 text-sm flex items-center gap-3"
                    >
                      <span className="font-mono font-semibold text-blue-700 w-14 shrink-0">{c.code}</span>
                      <div>
                        <span className="text-gray-700">{c.description}</span>
                        <span className="ml-2 text-xs text-gray-400">{c.category}</span>
                      </div>
                    </button>
                  ))
                )}
              </div>
            )}
          </div>
          {errors.procedure_codes && <p className="text-red-500 text-xs mt-1">{errors.procedure_codes}</p>}
        </div>

        <div className="grid grid-cols-2 gap-4">
          {/* Billed Amount */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Billed Amount ($) <span className="text-red-500">*</span></label>
            <input
              type="number"
              min="0.01"
              step="0.01"
              placeholder="0.00"
              value={form.billed_amount}
              onChange={e => setForm(f => ({ ...f, billed_amount: e.target.value }))}
              className="w-full border border-gray-200 rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            {errors.billed_amount && <p className="text-red-500 text-xs mt-1">{errors.billed_amount}</p>}
          </div>

          {/* Submission Date */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Date of Service <span className="text-red-500">*</span></label>
            <input
              type="date"
              value={form.submission_date}
              onChange={e => setForm(f => ({ ...f, submission_date: e.target.value }))}
              className="w-full border border-gray-200 rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Patient ID <span className="text-gray-400 font-normal">(optional)</span></label>
            <input
              type="text"
              placeholder="e.g. PT001"
              value={form.patient_id}
              onChange={e => setForm(f => ({ ...f, patient_id: e.target.value }))}
              className="w-full border border-gray-200 rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Claim ID <span className="text-gray-400 font-normal">(auto if blank)</span></label>
            <input
              type="text"
              placeholder="e.g. C026"
              value={form.claim_id}
              onChange={e => setForm(f => ({ ...f, claim_id: e.target.value.toUpperCase() }))}
              className="w-full border border-gray-200 rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
        </div>

        {errors.submit && (
          <div className="bg-red-50 border border-red-100 rounded-lg px-4 py-3 text-sm text-red-700">
            {errors.submit}
          </div>
        )}

        <div className="flex items-center gap-3 pt-2">
          <button
            type="submit"
            disabled={mutation.isPending}
            className="bg-blue-600 text-white px-6 py-2.5 rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-60 transition-colors"
          >
            {mutation.isPending ? 'Submitting...' : 'Submit Claim'}
          </button>
          <button
            type="button"
            onClick={() => navigate('/claims')}
            className="text-gray-500 text-sm hover:underline"
          >
            Cancel
          </button>
        </div>
      </form>
    </div>
  )
}
