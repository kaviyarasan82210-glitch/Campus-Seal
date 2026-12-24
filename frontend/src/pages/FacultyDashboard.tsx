import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { FilePlus2, FileSignature, Send } from 'lucide-react'
import { StatusBadge } from '../components/VerificationBadge'
import { useAuth } from '../contexts/AuthContext'
import {
  fetchCirculars,
  getApiErrorMessage,
  publishCircular,
  signCircular,
  submitCircular,
} from '../services/api'
import type { Circular } from '../types'

export function FacultyDashboard() {
  const { user } = useAuth()
  const [circulars, setCirculars] = useState<Circular[]>([])
  const [notice, setNotice] = useState<{ kind: 'ok' | 'err'; text: string } | null>(null)
  const [loading, setLoading] = useState(true)

  async function load() {
    setLoading(true)
    try {
      const list = await fetchCirculars()
      setCirculars(list)
    } finally {
      setLoading(false)
    }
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

  const mine = circulars.filter((c) => c.created_by_id === user?.id)
  const published = mine.filter((c) => c.status === 'published').length
  const pending = mine.filter((c) => c.status === 'pending_approval').length
  const approved = mine.filter((c) => c.status === 'approved').length

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Faculty Dashboard</h1>
          <p className="text-sm text-slate-600">
            {user?.full_name} ·{' '}
            {user?.can_publish ? (
              <span className="font-semibold text-emerald-700">Authorised RSA Publisher</span>
            ) : (
              <span className="font-medium text-amber-800">Draft &amp; Submit Permission Only</span>
            )}
          </p>
        </div>
        <Link
          to="/circulars/new"
          className="inline-flex items-center gap-2 rounded-md bg-navy-900 px-4 py-2 text-sm font-semibold text-white hover:bg-navy-800"
        >
          <FilePlus2 className="h-4 w-4" />
          New Circular
        </Link>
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

      <div className="grid gap-4 sm:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs font-semibold uppercase text-slate-500">My Circulars</p>
          <p className="mt-1 text-3xl font-bold text-navy-900">{mine.length}</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs font-semibold uppercase text-slate-500">Pending Approval</p>
          <p className="mt-1 text-3xl font-bold text-blue-700">{pending}</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs font-semibold uppercase text-slate-500">Approved (Ready)</p>
          <p className="mt-1 text-3xl font-bold text-indigo-700">{approved}</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs font-semibold uppercase text-slate-500">Published</p>
          <p className="mt-1 text-3xl font-bold text-emerald-700">{published}</p>
        </div>
      </div>

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
        <div className="border-b border-slate-200 px-5 py-4">
          <h2 className="font-semibold text-navy-900">Circular History &amp; Signing Actions</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-navy-50 text-xs uppercase text-navy-900">
              <tr>
                <th className="px-4 py-3">Circular</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Signature</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading && (
                <tr>
                  <td colSpan={4} className="px-4 py-6 text-center text-slate-500">
                    Loading circulars...
                  </td>
                </tr>
              )}
              {!loading && mine.length === 0 && (
                <tr>
                  <td colSpan={4} className="px-4 py-6 text-center text-slate-500">
                    You have not created any circulars yet.
                  </td>
                </tr>
              )}
              {mine.map((c) => (
                <tr key={c.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3">
                    <p className="font-semibold text-navy-900">{c.title}</p>
                    <p className="font-mono text-xs text-slate-500">
                      {c.circular_code} · v{c.version} · {c.department_name}
                    </p>
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge status={c.status} />
                  </td>
                  <td className="px-4 py-3 text-xs text-slate-600">
                    {c.is_signed ? (
                      <span className="font-semibold text-emerald-700">
                        Signed ({c.signing_key_id})
                      </span>
                    ) : (
                      <span>Unsigned</span>
                    )}
                  </td>
                  <td className="px-4 py-3 text-right">
                    <div className="inline-flex flex-wrap justify-end gap-1.5">
                      {c.status === 'draft' && (
                        <button
                          type="button"
                          onClick={() =>
                            void runAction('Submitted', () => submitCircular(c.id))
                          }
                          className="inline-flex items-center gap-1 rounded bg-blue-700 px-2.5 py-1 text-xs font-semibold text-white hover:bg-blue-800"
                        >
                          <Send className="h-3 w-3" />
                          Submit
                        </button>
                      )}
                      {c.status === 'approved' && user?.can_publish && !c.is_signed && (
                        <button
                          type="button"
                          onClick={() =>
                            void runAction('Signed (RSA-PSS)', () => signCircular(c.id))
                          }
                          className="inline-flex items-center gap-1 rounded bg-navy-900 px-2.5 py-1 text-xs font-semibold text-white hover:bg-navy-800"
                        >
                          <FileSignature className="h-3 w-3" />
                          Sign
                        </button>
                      )}
                      {c.status === 'approved' && user?.can_publish && c.is_signed && (
                        <button
                          type="button"
                          onClick={() =>
                            void runAction('Published', () => publishCircular(c.id))
                          }
                          className="rounded bg-emerald-700 px-2.5 py-1 text-xs font-semibold text-white hover:bg-emerald-800"
                        >
                          Publish
                        </button>
                      )}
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
