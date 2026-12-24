import { useEffect, useState } from 'react'
import { History } from 'lucide-react'
import { fetchAuditLogs } from '../services/api'
import type { AuditLog } from '../types'

export function AuditHistoryPage() {
  const [logs, setLogs] = useState<AuditLog[]>([])
  const [filter, setFilter] = useState('')

  async function load() {
    setLogs(await fetchAuditLogs(filter || undefined))
  }

  useEffect(() => {
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return (
    <div className="space-y-5">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold text-navy-900">
            <History className="h-6 w-6 text-navy-700" />
            Security Audit History
          </h1>
          <p className="text-sm text-slate-600">
            Immutable-style log of logins, key management, circular approvals, signatures, and revocations.
          </p>
        </div>
        <div className="flex gap-2">
          <input
            type="text"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            placeholder="Filter action (e.g. circular.)"
            className="rounded-md border border-slate-300 px-3 py-1.5 text-sm"
          />
          <button
            type="button"
            onClick={() => void load()}
            className="rounded-md bg-navy-900 px-3 py-1.5 text-xs font-semibold text-white"
          >
            Filter
          </button>
        </div>
      </div>

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-navy-50 text-xs uppercase text-navy-900">
              <tr>
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">Actor</th>
                <th className="px-4 py-3">Action</th>
                <th className="px-4 py-3">Target</th>
                <th className="px-4 py-3">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {logs.map((log) => (
                <tr key={log.id} className="hover:bg-slate-50">
                  <td className="whitespace-nowrap px-4 py-2.5 text-xs text-slate-500">
                    {new Date(log.created_at).toLocaleString()}
                  </td>
                  <td className="px-4 py-2.5 text-xs font-medium text-navy-900">
                    {log.actor_email}
                  </td>
                  <td className="px-4 py-2.5">
                    <span className="rounded bg-navy-100 px-2 py-0.5 font-mono text-[11px] font-semibold text-navy-900">
                      {log.action}
                    </span>
                  </td>
                  <td className="px-4 py-2.5 font-mono text-xs text-slate-700">
                    {log.target_type}:{log.target_id}
                  </td>
                  <td className="px-4 py-2.5 text-xs text-slate-600">{log.details}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
