import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Download, GitBranch, Search } from 'lucide-react'
import { StatusBadge } from '../components/VerificationBadge'
import { useAuth } from '../contexts/AuthContext'
import {
  fetchCirculars,
  fetchDepartments,
  getCircularDownloadUrl,
} from '../services/api'
import type { Circular, Department } from '../types'

export function CircularsListPage() {
  const { user } = useAuth()
  const [circulars, setCirculars] = useState<Circular[]>([])
  const [departments, setDepartments] = useState<Department[]>([])
  const [search, setSearch] = useState('')
  const [deptId, setDeptId] = useState<number | ''>('')
  const [category, setCategory] = useState('')

  async function load() {
    const [list, depts] = await Promise.all([
      fetchCirculars({ search, department_id: deptId, category }),
      fetchDepartments(),
    ])
    setCirculars(list)
    setDepartments(depts)
  }

  useEffect(() => {
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [deptId, category])

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-navy-900">Academic Circulars</h1>
        <p className="text-sm text-slate-600">
          Search, filter, download official PDFs, or verify digital signatures.
        </p>
      </div>

      <div className="grid gap-3 rounded-xl border border-slate-200 bg-white p-4 sm:grid-cols-4">
        <div className="relative sm:col-span-2">
          <Search className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && void load()}
            placeholder="Search circulars..."
            className="w-full rounded-md border border-slate-300 py-2 pr-3 pl-9 text-sm"
          />
        </div>
        <select
          value={deptId}
          onChange={(e) => setDeptId(e.target.value ? Number(e.target.value) : '')}
          className="rounded-md border border-slate-300 px-3 py-2 text-sm"
        >
          <option value="">All Departments</option>
          {departments.map((d) => (
            <option key={d.id} value={d.id}>
              {d.name}
            </option>
          ))}
        </select>
        <div className="flex gap-2">
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="flex-1 rounded-md border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">All Categories</option>
            <option value="Examinations">Examinations</option>
            <option value="Fees">Fees</option>
            <option value="Events">Events</option>
            <option value="Academics">Academics</option>
            <option value="Administration">Administration</option>
          </select>
          <button
            type="button"
            onClick={() => void load()}
            className="rounded-md bg-navy-900 px-3 py-2 text-xs font-semibold text-white"
          >
            Go
          </button>
        </div>
      </div>

      <div className="grid gap-4">
        {circulars.map((c) => (
          <div
            key={c.id}
            className="flex flex-col justify-between gap-4 rounded-xl border border-slate-200 bg-white p-5 sm:flex-row sm:items-center"
          >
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
              <h2 className="mt-1 font-bold text-navy-900">{c.title}</h2>
              <p className="text-xs text-slate-600">
                {c.department_name} · {c.category} · Issue {c.issue_date}
              </p>
              {c.description && (
                <p className="mt-1 text-xs text-slate-500">{c.description}</p>
              )}
            </div>

            <div className="flex flex-wrap gap-2">
              <a
                href={getCircularDownloadUrl(c.id)}
                className="inline-flex items-center gap-1 rounded-md border border-slate-300 px-3 py-1.5 text-xs font-semibold text-navy-900 hover:bg-slate-50"
              >
                <Download className="h-3.5 w-3.5" />
                PDF
              </a>
              {(c.status === 'published' || c.status === 'revoked') && (
                <Link
                  to="/upload"
                  className="rounded-md bg-navy-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-navy-800"
                >
                  Verify Document
                </Link>
              )}
              {(user?.role === 'admin' || user?.role === 'faculty') &&
                (c.status === 'published' || c.status === 'revoked') && (
                  <Link
                    to={`/circulars/new?parent=${c.id}`}
                    className="inline-flex items-center gap-1 rounded-md border border-navy-200 bg-navy-50 px-3 py-1.5 text-xs font-semibold text-navy-900 hover:bg-navy-100"
                  >
                    <GitBranch className="h-3.5 w-3.5" />
                    New Version
                  </Link>
                )}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
