import { useEffect, useState } from 'react'
import { CheckCircle2, FileSignature, ShieldOff, Send } from 'lucide-react'
import { StatusBadge } from '../components/VerificationBadge'
import { useAuth } from '../contexts/AuthContext'
import {
  approveCircular,
  fetchCirculars,
  getApiErrorMessage,
  publishCircular,
  revokeCircular,
  signCircular,
  submitCircular,
} from '../services/api'
import type { Circular } from '../types'

export function ApprovalsPage() {
  const { user } = useAuth()
  const [circulars, setCirculars] = useState<Circular[]>([])
  const [revokeReason, setRevokeReason] = useState<Record<number, string>>({})
  const [notice, setNotice] = useState<{ kind: 'ok' | 'err'; text: string } | null>(null)

  async function load() {
    setCirculars(await fetchCirculars())
  }

  useEffect(() => {
    void load()
  }, [])

  async function runAction(label: string, fn: () => Promise<Circular>) {
    setNotice(null)
    try {
      const updated = await fn()
      setNotice({ kind: 'ok', text: `${label}: ${updated.circular_code}` })
      await load()
    } catch (err) {
      setNotice({ kind: 'err', text: getApiErrorMessage(err, `${label} failed.`) })
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-navy-900">
          {user?.role === 'admin'
            ? 'Circular Approval, Signing & Revocation'
            : 'Circular Signing & Publication'}
        </h1>
        <p className="text-sm text-slate-600">
          Unapproved circulars cannot be signed or published. Published circulars are immutable — issue a new version for corrections.
        </p>
      </div>

      {notice && (
        <div
          className={`rounded-lg border px-4 py-3 text-sm ${
            notice.kind === 'ok'
              ? 'border-emerald-200 bg-emerald-50 text-emerald-900'
              : 'border-red-200 bg-red-50 text-red-900'
          }`}
        >
          {notice.text}
        </div>
      )}

      <div className="space-y-4">
        {circulars.map((c) => (
          <div
            key={c.id}
            className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs"
          >
            <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono text-xs font-bold text-navy-700">
                    {c.circular_code}
                  </span>
                  <StatusBadge status={c.status} />
                  <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-600">
                    v{c.version}
                  </span>
                </div>
                <h2 className="mt-1 text-base font-bold text-navy-900">{c.title}</h2>
                <p className="mt-0.5 text-xs text-slate-600">
                  {c.department_name} · {c.category} · Created by {c.creator_name}
                </p>
                {c.is_signed && (
                  <p className="mt-1 font-mono text-[11px] text-emerald-700">
                    ✓ Signed with {c.signature_algorithm} · Key {c.signing_key_id}
                  </p>
                )}
                {c.revocation_reason && (
                  <p className="mt-1 text-xs font-medium text-amber-800">
                    Revoked: {c.revocation_reason}
                  </p>
                )}
              </div>

              <div className="flex flex-wrap gap-2">
                {c.status === 'draft' && (
                  <button
                    type="button"
                    onClick={() => void runAction('Submitted', () => submitCircular(c.id))}
                    className="inline-flex items-center gap-1 rounded-md bg-blue-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-blue-800"
                  >
                    <Send className="h-3.5 w-3.5" />
                    Submit
                  </button>
                )}

                {user?.role === 'admin' &&
                  (c.status === 'draft' || c.status === 'pending_approval') && (
                    <button
                      type="button"
                      onClick={() => void runAction('Approved', () => approveCircular(c.id))}
                      className="inline-flex items-center gap-1 rounded-md bg-indigo-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-800"
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      Approve
                    </button>
                  )}

                {c.status === 'approved' &&
                  !c.is_signed &&
                  (user?.role === 'admin' ||
                    (user?.can_publish && c.created_by_id === user.id)) && (
                    <button
                      type="button"
                      onClick={() =>
                        void runAction('Signed (RSA-PSS)', () => signCircular(c.id))
                      }
                      className="inline-flex items-center gap-1 rounded-md bg-navy-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-navy-800"
                    >
                      <FileSignature className="h-3.5 w-3.5" />
                      Sign (RSA-PSS)
                    </button>
                  )}

                {c.status === 'approved' &&
                  c.is_signed &&
                  (user?.role === 'admin' ||
                    (user?.can_publish && c.created_by_id === user.id)) && (
                    <button
                      type="button"
                      onClick={() => void runAction('Published', () => publishCircular(c.id))}
                      className="rounded-md bg-emerald-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-800"
                    >
                      Publish
                    </button>
                  )}

              </div>
            </div>

            {user?.role === 'admin' && c.status === 'published' && (
              <div className="mt-4 flex flex-col gap-2 border-t border-slate-100 pt-3 sm:flex-row">
                <input
                  type="text"
                  value={revokeReason[c.id] ?? ''}
                  onChange={(e) =>
                    setRevokeReason((prev) => ({ ...prev, [c.id]: e.target.value }))
                  }
                  placeholder="Reason to revoke this circular (min 5 chars)..."
                  className="flex-1 rounded-md border border-slate-300 px-3 py-1.5 text-xs"
                />
                <button
                  type="button"
                  disabled={(revokeReason[c.id] ?? '').trim().length < 5}
                  onClick={() =>
                    void runAction('Revoked', () =>
                      revokeCircular(c.id, revokeReason[c.id].trim()),
                    )
                  }
                  className="inline-flex items-center justify-center gap-1 rounded-md bg-amber-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-amber-700 disabled:opacity-50"
                >
                  <ShieldOff className="h-3.5 w-3.5" />
                  Revoke Circular
                </button>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}
