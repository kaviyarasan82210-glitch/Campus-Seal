import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { FileSearch, History, Upload } from 'lucide-react'
import { useAuth } from '../contexts/AuthContext'
import { fetchVerificationHistory, type VerificationSummary } from '../services/platformApi'

export function UserDashboard() {
  const { user } = useAuth()
  const [history, setHistory] = useState<VerificationSummary[]>([])

  useEffect(() => {
    void fetchVerificationHistory().then(setHistory).catch(() => setHistory([]))
  }, [])

  const verified = history.filter((h) => h.status === 'VERIFIED OFFICIAL' || h.status === 'Verified').length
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
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Dashboard</h1>
          <p className="text-sm text-slate-600">
            Welcome back, {user?.full_name}. Verify Anna University documents anytime.
          </p>
        </div>
        <div className="flex gap-2">
          <Link
            to="/upload"
            className="inline-flex items-center gap-1.5 rounded-md bg-navy-900 px-4 py-2 text-xs font-semibold text-white hover:bg-navy-800"
          >
            <Upload className="h-4 w-4" />
            Verify a Document
          </Link>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs font-semibold uppercase text-slate-500">Total Checks</p>
          <p className="mt-1 text-3xl font-bold text-navy-900">{history.length}</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs font-semibold uppercase text-slate-500">Verified Official</p>
          <p className="mt-1 text-3xl font-bold text-emerald-700">{verified}</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs font-semibold uppercase text-slate-500">Not Verified</p>
          <p className="mt-1 text-3xl font-bold text-red-700">{notVerified}</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs font-semibold uppercase text-slate-500">Unverified</p>
          <p className="mt-1 text-3xl font-bold text-amber-700">{unverified}</p>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <div className="flex items-center justify-between">
          <h2 className="flex items-center gap-2 font-bold text-navy-900">
            <History className="h-4 w-4" />
            Recent Verifications
          </h2>
          <Link to="/history" className="text-xs font-semibold text-navy-700 hover:underline">
            View All
          </Link>
        </div>

        <div className="mt-4 divide-y divide-slate-100">
          {history.slice(0, 6).map((item) => (
            <div key={item.id} className="flex items-center justify-between py-3 text-sm">
              <div>
                <p className="font-semibold text-navy-900">{item.filename}</p>
                <p className="font-mono text-xs text-slate-500">
                  {item.verification_code} · {item.confidence_score.toFixed(1)}%
                </p>
              </div>
              <Link
                to={`/results/${item.verification_code}`}
                className="inline-flex items-center gap-1 rounded bg-navy-50 px-3 py-1 text-xs font-semibold text-navy-900 hover:bg-navy-100"
              >
                <FileSearch className="h-3.5 w-3.5" />
                {item.status}
              </Link>
            </div>
          ))}
          {history.length === 0 && (
            <p className="py-6 text-center text-sm text-slate-500">
              No verifications yet. Upload an academic document to begin.
            </p>
          )}
        </div>
      </div>
    </div>
  )
}
