import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ClipboardCheck } from 'lucide-react'
import {
  fetchAdminReviews,
  resolveAdminReview,
  type AdminReviewItem,
} from '../services/platformApi'

export function AdminReviewsPage() {
  const [reviews, setReviews] = useState<AdminReviewItem[]>([])
  const [notes, setNotes] = useState<Record<number, string>>({})
  const [override, setOverride] = useState<Record<number, string>>({})

  async function load() {
    setReviews(await fetchAdminReviews())
  }

  useEffect(() => {
    void load()
  }, [])

  async function handleResolve(id: number, status: 'resolved' | 'dismissed') {
    const admin_notes = (notes[id] ?? '').trim() || 'Reviewed manually by administrator.'
    await resolveAdminReview(id, {
      status,
      admin_notes,
      override_verdict: override[id] || null,
    })
    await load()
  }

  return (
    <div className="space-y-5">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold text-navy-900">
          <ClipboardCheck className="h-6 w-6 text-navy-700" />
          Manual Review Dashboard
        </h1>
        <p className="text-sm text-slate-600">
          Review user-reported verification disputes and override verdicts when warranted.
        </p>
      </div>

      <div className="space-y-4">
        {reviews.length === 0 && (
          <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
            No manual review requests open right now.
          </div>
        )}
        {reviews.map((rev) => (
          <div key={rev.id} className="rounded-xl border border-slate-200 bg-white p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <Link
                  to={`/results/${rev.verification_code}`}
                  className="font-mono text-sm font-bold text-navy-700 hover:underline"
                >
                  {rev.verification_code}
                </Link>
                <span className="ml-2 text-xs text-slate-500">{rev.filename}</span>
              </div>
              <span
                className={`rounded-full px-2.5 py-0.5 text-xs font-bold uppercase ${
                  rev.status === 'open'
                    ? 'bg-amber-100 text-amber-900'
                    : 'bg-emerald-100 text-emerald-800'
                }`}
              >
                {rev.status}
              </span>
            </div>

            <p className="mt-2 text-sm text-slate-700">
              <strong>User report:</strong> {rev.user_comment}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Current verdict: <strong>{rev.current_verdict}</strong>
            </p>

            {rev.status === 'open' ? (
              <div className="mt-3 grid gap-2 sm:grid-cols-4">
                <input
                  type="text"
                  value={notes[rev.id] ?? ''}
                  onChange={(e) => setNotes((p) => ({ ...p, [rev.id]: e.target.value }))}
                  placeholder="Admin review notes..."
                  className="rounded border border-slate-300 px-3 py-1.5 text-xs sm:col-span-2"
                />
                <select
                  value={override[rev.id] ?? ''}
                  onChange={(e) => setOverride((p) => ({ ...p, [rev.id]: e.target.value }))}
                  className="rounded border border-slate-300 px-2 py-1.5 text-xs"
                >
                  <option value="">Keep current status</option>
                  <option value="VERIFIED OFFICIAL">Override → VERIFIED OFFICIAL</option>
                  <option value="NOT VERIFIED">Override → NOT VERIFIED</option>
                  <option value="UNVERIFIED">Override → UNVERIFIED</option>
                </select>
                <div className="flex gap-1.5">
                  <button
                    type="button"
                    onClick={() => void handleResolve(rev.id, 'resolved')}
                    className="flex-1 rounded bg-navy-900 px-2 py-1.5 text-xs font-semibold text-white"
                  >
                    Resolve
                  </button>
                  <button
                    type="button"
                    onClick={() => void handleResolve(rev.id, 'dismissed')}
                    className="rounded border border-slate-300 px-2 py-1.5 text-xs font-medium"
                  >
                    Dismiss
                  </button>
                </div>
              </div>
            ) : (
              <p className="mt-2 rounded bg-slate-50 p-2 text-xs text-slate-600">
                <strong>Admin note:</strong> {rev.admin_notes}{' '}
                {rev.override_verdict && `(Override: ${rev.override_verdict})`}
              </p>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}
