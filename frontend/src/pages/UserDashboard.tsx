import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { FileSearch, History, Upload } from 'lucide-react'
import { fetchVerificationHistory, type VerificationSummary } from '../services/platformApi'

export function UserDashboard() {
  const [history, setHistory] = useState<VerificationSummary[]>([])

  useEffect(() => {
    void fetchVerificationHistory().then(setHistory).catch(() => setHistory([]))
  }, [])

  const verified = history.filter(
    (h) => h.status === 'VERIFIED OFFICIAL' || h.status === 'VERIFIED' || h.status === 'Verified',
  ).length
  const notVerified = history.filter(
    (h) =>
      h.status === 'NOT VERIFIED' ||
      h.status === 'Verification Failed' ||
      h.status === 'Suspicious',
  ).length
  const unverified = history.filter(
    (h) =>
      h.status === 'UNVERIFIED' ||
      h.status === 'Unable to Verify' ||
      h.status === 'Partially Verified' ||
      h.status === 'Pending Manual Review',
  ).length

  return (
    <div className="min-w-0 space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div className="min-w-0">
          <h1 className="text-2xl font-bold text-navy-900">Dashboard</h1>
          <p className="mt-1 text-sm leading-relaxed text-slate-600">
            Welcome Back! Manage your academic document verification activities in one place. Upload PDF documents, review verification results and track your verification history.
          </p>
        </div>
        <div className="flex shrink-0 gap-2">
          <Link
            to="/upload"
            className="inline-flex min-h-[44px] w-full items-center justify-center gap-1.5 rounded-md bg-navy-900 px-4 py-2.5 text-sm font-semibold text-white hover:bg-navy-800 sm:w-auto sm:text-xs"
          >
            <Upload className="h-4 w-4" />
            Verify a Document
          </Link>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4 sm:p-5">
          <p className="text-[11px] font-semibold uppercase text-slate-500 sm:text-xs">Total Checks</p>
          <p className="mt-1 text-2xl font-bold text-navy-900 sm:text-3xl">{history.length}</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 sm:p-5">
          <p className="text-[11px] font-semibold uppercase text-slate-500 sm:text-xs">Verified Official</p>
          <p className="mt-1 text-2xl font-bold text-emerald-700 sm:text-3xl">{verified}</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 sm:p-5">
          <p className="text-[11px] font-semibold uppercase text-slate-500 sm:text-xs">Not Verified</p>
          <p className="mt-1 text-2xl font-bold text-red-700 sm:text-3xl">{notVerified}</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 sm:p-5">
          <p className="text-[11px] font-semibold uppercase text-slate-500 sm:text-xs">Unverified</p>
          <p className="mt-1 text-2xl font-bold text-amber-700 sm:text-3xl">{unverified}</p>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-4 sm:p-5">
        <div className="flex items-center justify-between gap-2">
          <h2 className="flex items-center gap-2 text-sm font-bold text-navy-900 sm:text-base">
            <History className="h-4 w-4 shrink-0" />
            Recent Verifications
          </h2>
          <Link to="/history" className="shrink-0 text-xs font-semibold text-navy-700 hover:underline">
            View All
          </Link>
        </div>

        <div className="mt-4 divide-y divide-slate-100">
          {history.slice(0, 6).map((item) => (
            <div
              key={item.id}
              className="flex flex-col gap-2 py-3 text-sm sm:flex-row sm:items-center sm:justify-between"
            >
              <div className="min-w-0">
                <p className="break-words font-semibold text-navy-900">{item.filename}</p>
                <p className="font-mono text-xs text-slate-500">
                  {item.verification_code} · {new Date(item.verified_at).toLocaleDateString()}
                </p>
              </div>
              <Link
                to={`/results/${item.verification_code}`}
                className="inline-flex min-h-[38px] shrink-0 items-center justify-center gap-1 rounded bg-navy-50 px-3 py-1.5 text-xs font-semibold text-navy-900 hover:bg-navy-100 sm:min-h-0"
              >
                <FileSearch className="h-3.5 w-3.5 shrink-0" />
                {item.status}
              </Link>
            </div>
          ))}
          {history.length === 0 && (
            <p className="py-6 text-center text-sm text-slate-500">
              No verifications yet. Upload an academic PDF document to begin.
            </p>
          )}
        </div>
      </div>
    </div>
  )
}
