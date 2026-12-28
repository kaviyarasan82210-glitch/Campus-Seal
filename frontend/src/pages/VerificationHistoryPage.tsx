import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Download, Search } from 'lucide-react'
import {
  fetchVerificationHistory,
  getVerificationReportUrl,
  type VerificationSummary,
} from '../services/platformApi'

export function VerificationHistoryPage() {
  const [rows, setRows] = useState<VerificationSummary[]>([])
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('')

  async function load() {
    setRows(
      await fetchVerificationHistory({
        search: search || undefined,
        status: statusFilter || undefined,
      }),
    )
  }

  useEffect(() => {
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusFilter])

  const badgeCls = (status: string) =>
    status === 'VERIFIED' || status === 'VERIFIED OFFICIAL' || status === 'Verified'
      ? 'bg-emerald-100 text-emerald-800'
      : status === 'NOT VERIFIED' || status === 'Verification Failed' || status === 'Suspicious'
        ? 'bg-red-100 text-red-800'
        : 'bg-amber-100 text-amber-900'

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-navy-900">Verification History</h1>
        <p className="mt-1 text-sm leading-relaxed text-slate-600">
          Review your previous document verification attempts, processing details and verification results.
        </p>
      </div>

      <div className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-4 sm:flex-row">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && void load()}
            placeholder="Search by filename or verification ID..."
            className="w-full rounded-md border border-slate-300 py-2 pr-3 pl-9 text-sm"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-md border border-slate-300 px-3 py-2 text-sm"
        >
          <option value="">All Statuses</option>
          <option value="VERIFIED OFFICIAL">VERIFIED OFFICIAL</option>
          <option value="UNVERIFIED">UNVERIFIED</option>
          <option value="NOT VERIFIED">NOT VERIFIED</option>
        </select>
        <button
          type="button"
          onClick={() => void load()}
          className="rounded-md bg-navy-900 px-4 py-2 text-xs font-semibold text-white"
        >
          Filter
        </button>
      </div>

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-navy-50 text-xs uppercase text-navy-900">
              <tr>
                <th className="px-4 py-3">Document</th>
                <th className="px-4 py-3">University</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Confidence</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {rows.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-slate-500">
                    No verification records yet.{' '}
                    <Link to="/upload" className="font-semibold text-navy-700 hover:underline">
                      Verify your first document
                    </Link>
                  </td>
                </tr>
              )}
              {rows.map((r) => (
                <tr key={r.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3">
                    <p className="break-words font-semibold text-navy-900">{r.filename}</p>
                    <p className="font-mono text-xs text-slate-500">
                      {r.verification_code} · {new Date(r.verified_at).toLocaleString()}
                    </p>
                  </td>
                  <td className="px-4 py-3 text-xs text-slate-700">{r.claimed_university}</td>
                  <td className="px-4 py-3">
                    <span className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${badgeCls(r.status)}`}>
                      {r.status}
                    </span>
                  </td>
                  <td className="px-4 py-3 font-mono text-xs font-semibold">
                    {r.confidence_score.toFixed(1)}%
                  </td>
                  <td className="px-4 py-3 text-right">
                    <div className="inline-flex gap-2">
                      <Link
                        to={`/results/${r.verification_code}`}
                        className="rounded bg-navy-900 px-2.5 py-1 text-xs font-semibold text-white"
                      >
                        View
                      </Link>
                      <a
                        href={getVerificationReportUrl(r.verification_code)}
                        className="inline-flex items-center gap-1 rounded border border-slate-300 px-2.5 py-1 text-xs font-medium hover:bg-slate-100"
                      >
                        <Download className="h-3.5 w-3.5" />
                        PDF
                      </a>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
