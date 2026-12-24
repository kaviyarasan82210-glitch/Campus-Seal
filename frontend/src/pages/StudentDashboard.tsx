import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Download, FileSearch, Search } from 'lucide-react'
import { StatusBadge } from '../components/VerificationBadge'
import { useAuth } from '../contexts/AuthContext'
import {
  fetchCirculars,
  fetchDepartments,
  getCircularDownloadUrl,
} from '../services/api'
import type { Circular, Department } from '../types'

export function StudentDashboard() {
  const { user } = useAuth()
  const [circulars, setCirculars] = useState<Circular[]>([])
  const [departments, setDepartments] = useState<Department[]>([])
  const [search, setSearch] = useState('')
  const [deptId, setDeptId] = useState<number | ''>('')
  const [category, setCategory] = useState('')
  const [loading, setLoading] = useState(true)

  async function load() {
    setLoading(true)
    try {
      const [list, depts] = await Promise.all([
        fetchCirculars({ search, department_id: deptId, category }),
        fetchDepartments(),
      ])
      setCirculars(list)
      setDepartments(depts)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [deptId, category])

  const publishedCount = circulars.filter((c) => c.status === 'published').length
  const revokedCount = circulars.filter((c) => c.status === 'revoked').length

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">
            Student Dashboard
          </h1>
          <p className="text-sm text-slate-600">
            Welcome, {user?.full_name}. Browse official circulars and verify authenticity anytime.
          </p>
        </div>
        <div className="flex gap-2">
          <Link
            to="/upload"
            className="inline-flex items-center gap-1.5 rounded-md bg-navy-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-navy-800"
          >
            <FileSearch className="h-4 w-4" />
            Verify Document
          </Link>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs font-semibold uppercase text-slate-500">Visible Circulars</p>
          <p className="mt-1 text-3xl font-bold text-navy-900">{circulars.length}</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs font-semibold uppercase text-slate-500">Active &amp; Signed</p>
          <p className="mt-1 text-3xl font-bold text-emerald-700">{publishedCount}</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs font-semibold uppercase text-slate-500">Revoked Notices</p>
          <p className="mt-1 text-3xl font-bold text-amber-700">{revokedCount}</p>
        </div>
      </div>

      {/* Filters */}
      <div className="grid gap-3 rounded-xl border border-slate-200 bg-white p-4 sm:grid-cols-4">
        <div className="relative sm:col-span-2">
          <Search className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && void load()}
            placeholder="Search by title or circular ID..."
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

      {/* List */}
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-navy-50 text-xs uppercase text-navy-900">
              <tr>
                <th className="px-4 py-3">Circular</th>
                <th className="px-4 py-3">Department</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading && (
                <tr>
                  <td colSpan={4} className="px-4 py-6 text-center text-slate-500">
                    Loading official circulars...
                  </td>
                </tr>
              )}
              {!loading && circulars.length === 0 && (
                <tr>
                  <td colSpan={4} className="px-4 py-6 text-center text-slate-500">
                    No matching circulars found.
                  </td>
                </tr>
              )}
              {circulars.map((c) => (
                <tr key={c.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3">
                    <p className="font-semibold text-navy-900">{c.title}</p>
                    <p className="font-mono text-xs text-slate-500">
                      {c.circular_code} · {c.category} · Issue {c.issue_date}
                    </p>
                    {c.revocation_reason && (
                      <p className="mt-1 text-xs font-medium text-amber-800">
                        Revoked: {c.revocation_reason}
                      </p>
                    )}
                  </td>
                  <td className="px-4 py-3 text-slate-700">{c.department_name}</td>
                  <td className="px-4 py-3">
                    <StatusBadge status={c.status} />
                  </td>
                  <td className="px-4 py-3 text-right">
                    <div className="inline-flex items-center gap-1.5">
                      <a
                        href={getCircularDownloadUrl(c.id)}
                        className="inline-flex items-center gap-1 rounded border border-slate-300 px-2.5 py-1 text-xs font-medium text-navy-900 hover:bg-slate-100"
                      >
                        <Download className="h-3.5 w-3.5" />
                        PDF
                      </a>
                      <Link
                        to="/upload"
                        className="rounded bg-navy-900 px-2.5 py-1 text-xs font-semibold text-white hover:bg-navy-800"
                      >
                        Verify
                      </Link>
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
