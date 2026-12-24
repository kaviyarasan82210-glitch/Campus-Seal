import { type FormEvent, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  Tooltip,
} from 'chart.js'
import { Bar } from 'react-chartjs-2'
import { KeyRound, ShieldCheck, UserPlus, Building2 } from 'lucide-react'
import {
  createDepartment,
  createUser,
  fetchDashboardStats,
  fetchDepartments,
  fetchSigningKeys,
  fetchUsers,
  generateSigningKey,
  getApiErrorMessage,
  updateSigningKey,
  updateUser,
} from '../services/api'
import type { DashboardStats, Department, SigningKey, User, UserRole } from '../types'

ChartJS.register(CategoryScale, LinearScale, BarElement, ArcElement, Tooltip, Legend)

export function AdminDashboard() {
  const [stats, setStats] = useState<DashboardStats | null>(null)
  const [users, setUsers] = useState<User[]>([])
  const [departments, setDepartments] = useState<Department[]>([])
  const [keys, setKeys] = useState<SigningKey[]>([])
  const [notice, setNotice] = useState<{ kind: 'ok' | 'err'; text: string } | null>(null)

  // New user form
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState<UserRole>('faculty')
  const [deptId, setDeptId] = useState<number | ''>('')
  const [canPublish, setCanPublish] = useState(true)

  // New department form
  const [deptName, setDeptName] = useState('')
  const [deptCode, setDeptCode] = useState('')

  async function loadAll() {
    const [s, u, d, k] = await Promise.all([
      fetchDashboardStats(),
      fetchUsers(),
      fetchDepartments(),
      fetchSigningKeys(),
    ])
    setStats(s)
    setUsers(u)
    setDepartments(d)
    setKeys(k)
  }

  useEffect(() => {
    void loadAll()
  }, [])

  async function handleCreateUser(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setNotice(null)
    try {
      const created = await createUser({
        full_name: fullName,
        email,
        password,
        role,
        department_id: deptId ? Number(deptId) : null,
        can_publish: role === 'student' ? false : canPublish,
      })
      setFullName('')
      setEmail('')
      setPassword('')
      setNotice({ kind: 'ok', text: `Created ${created.role} account: ${created.email}` })
      await loadAll()
    } catch (err) {
      setNotice({ kind: 'err', text: getApiErrorMessage(err, 'Failed to create user.') })
    }
  }

  async function handleCreateDepartment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setNotice(null)
    try {
      const dept = await createDepartment(deptName, deptCode)
      setDeptName('')
      setDeptCode('')
      setNotice({ kind: 'ok', text: `Added department: ${dept.name} (${dept.code})` })
      await loadAll()
    } catch (err) {
      setNotice({ kind: 'err', text: getApiErrorMessage(err, 'Failed to add department.') })
    }
  }

  async function handleGenerateKey(ownerUserId: number) {
    setNotice(null)
    try {
      const created = await generateSigningKey(ownerUserId)
      setNotice({ kind: 'ok', text: `Generated RSA-3072 key: ${created.key_id}` })
      await loadAll()
    } catch (err) {
      setNotice({ kind: 'err', text: getApiErrorMessage(err, 'Key generation failed.') })
    }
  }

  const verificationLabels = Object.keys(stats?.verification_counts ?? {})
  const verificationValues = Object.values(stats?.verification_counts ?? {})

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Administrator Dashboard</h1>
          <p className="text-sm text-slate-600">
            Manage university users, departments, approvals, trusted RSA-3072 signing keys, and audit stats.
          </p>
        </div>
        <div className="flex gap-2">
          <Link
            to="/approvals"
            className="rounded-md bg-navy-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-navy-800"
          >
            Approvals &amp; Revoke
          </Link>
          <Link
            to="/audit"
            className="rounded-md border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-navy-900 hover:bg-slate-50"
          >
            Audit Logs
          </Link>
        </div>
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

      {/* KPI cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs font-semibold uppercase text-slate-500">Published Circulars</p>
          <p className="mt-1 text-3xl font-bold text-emerald-700">
            {stats?.published_circulars ?? '—'}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            {stats?.total_circulars ?? 0} total · {stats?.revoked_circulars ?? 0} revoked
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs font-semibold uppercase text-slate-500">Pending Approval</p>
          <p className="mt-1 text-3xl font-bold text-blue-700">
            {stats?.pending_approval ?? '—'}
          </p>
          <p className="mt-1 text-xs text-slate-500">{stats?.draft_circulars ?? 0} drafts</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs font-semibold uppercase text-slate-500">Portal Accounts</p>
          <p className="mt-1 text-3xl font-bold text-navy-900">{stats?.total_users ?? '—'}</p>
          <p className="mt-1 text-xs text-slate-500">
            {stats?.total_faculty ?? 0} faculty · {stats?.total_students ?? 0} students
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs font-semibold uppercase text-slate-500">Trusted Signing Keys</p>
          <p className="mt-1 text-3xl font-bold text-navy-900">{stats?.trusted_keys ?? '—'}</p>
          <p className="mt-1 text-xs text-slate-500">RSA-3072 · PSS · SHA-256</p>
        </div>
      </div>

      {/* Verification Chart */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
        <h2 className="text-base font-bold text-navy-900">Verification Results Breakdown</h2>
        <div className="mt-4 h-64">
          <Bar
            data={{
              labels: verificationLabels,
              datasets: [
                {
                  label: 'Verification Checks',
                  data: verificationValues,
                  backgroundColor: ['#059669', '#dc2626', '#d97706', '#f59e0b', '#991b1b'],
                  borderRadius: 6,
                },
              ],
            }}
            options={{
              responsive: true,
              maintainAspectRatio: false,
              plugins: { legend: { display: false } },
              scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
            }}
          />
        </div>
      </div>

      {/* Create User + Add Department */}
      <div className="grid gap-5 lg:grid-cols-3">
        <form
          onSubmit={(e) => void handleCreateUser(e)}
          className="space-y-3 rounded-xl border border-slate-200 bg-white p-5 lg:col-span-2"
        >
          <h2 className="flex items-center gap-2 text-base font-bold text-navy-900">
            <UserPlus className="h-5 w-5 text-navy-700" />
            Create Faculty / Student Account
          </h2>
          <div className="grid gap-3 sm:grid-cols-2">
            <input
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Full name"
              className="rounded-md border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              required
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="Email address"
              className="rounded-md border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              required
              type="password"
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Initial password (min 8 chars)"
              className="rounded-md border border-slate-300 px-3 py-2 text-sm"
            />
            <select
              value={role}
              onChange={(e) => setRole(e.target.value as UserRole)}
              className="rounded-md border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="faculty">Faculty</option>
              <option value="student">Student</option>
              <option value="admin">Admin</option>
            </select>
            <select
              value={deptId}
              onChange={(e) => setDeptId(e.target.value ? Number(e.target.value) : '')}
              className="rounded-md border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="">Assign Department (optional)</option>
              {departments.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name}
                </option>
              ))}
            </select>
            {role !== 'student' && (
              <label className="flex items-center gap-2 px-1 text-sm text-slate-700">
                <input
                  type="checkbox"
                  checked={canPublish}
                  onChange={(e) => setCanPublish(e.target.checked)}
                />
                Allow signing &amp; publishing
              </label>
            )}
          </div>
          <button
            type="submit"
            className="rounded-md bg-navy-900 px-4 py-2 text-xs font-semibold text-white hover:bg-navy-800"
          >
            Create Account
          </button>
        </form>

        <form
          onSubmit={(e) => void handleCreateDepartment(e)}
          className="space-y-3 rounded-xl border border-slate-200 bg-white p-5"
        >
          <h2 className="flex items-center gap-2 text-base font-bold text-navy-900">
            <Building2 className="h-5 w-5 text-navy-700" />
            Add Department
          </h2>
          <input
            required
            value={deptName}
            onChange={(e) => setDeptName(e.target.value)}
            placeholder="Department name"
            className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            required
            value={deptCode}
            onChange={(e) => setDeptCode(e.target.value)}
            placeholder="Code (e.g. ECE)"
            className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm uppercase"
          />
          <button
            type="submit"
            className="w-full rounded-md bg-navy-900 px-4 py-2 text-xs font-semibold text-white hover:bg-navy-800"
          >
            Add Department
          </button>
          <p className="text-xs text-slate-500">
            Existing: {departments.map((d) => d.code).join(', ') || 'None'}
          </p>
        </form>
      </div>

      {/* Users Table */}
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
        <div className="border-b border-slate-200 px-5 py-3.5">
          <h2 className="font-bold text-navy-900">Manage Users &amp; Publishing Permissions</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-navy-50 text-xs uppercase text-navy-900">
              <tr>
                <th className="px-4 py-2.5">User</th>
                <th className="px-4 py-2.5">Role</th>
                <th className="px-4 py-2.5">Department</th>
                <th className="px-4 py-2.5">Publish</th>
                <th className="px-4 py-2.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="px-4 py-2.5">
                    <p className="font-semibold text-navy-900">{u.full_name}</p>
                    <p className="text-xs text-slate-500">{u.email}</p>
                  </td>
                  <td className="px-4 py-2.5 uppercase text-xs font-semibold text-navy-800">
                    {u.role}
                  </td>
                  <td className="px-4 py-2.5 text-xs text-slate-600">
                    {u.department_name ?? '—'}
                  </td>
                  <td className="px-4 py-2.5 text-xs">
                    {u.can_publish ? (
                      <span className="rounded bg-emerald-100 px-2 py-0.5 font-semibold text-emerald-800">
                        Yes
                      </span>
                    ) : (
                      <span className="rounded bg-slate-100 px-2 py-0.5 text-slate-600">
                        No
                      </span>
                    )}
                  </td>
                  <td className="px-4 py-2.5 text-right">
                    <div className="inline-flex gap-1.5">
                      {u.role === 'faculty' && (
                        <button
                          type="button"
                          onClick={() =>
                            void updateUser(u.id, { can_publish: !u.can_publish }).then(loadAll)
                          }
                          className="rounded border border-slate-300 px-2 py-1 text-xs font-medium hover:bg-slate-100"
                        >
                          {u.can_publish ? 'Revoke Publish' : 'Grant Publish'}
                        </button>
                      )}
                      {u.role !== 'student' && (
                        <button
                          type="button"
                          onClick={() => void handleGenerateKey(u.id)}
                          className="inline-flex items-center gap-1 rounded bg-navy-900 px-2 py-1 text-xs font-semibold text-white hover:bg-navy-800"
                        >
                          <KeyRound className="h-3 w-3" />
                          New Key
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

      {/* Trusted Keys Registry */}
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
        <div className="flex items-center gap-2 border-b border-slate-200 px-5 py-3.5">
          <ShieldCheck className="h-5 w-5 text-navy-700" />
          <h2 className="font-bold text-navy-900">Trusted RSA-3072 Public Key Registry</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-navy-50 text-xs uppercase text-navy-900">
              <tr>
                <th className="px-4 py-2.5">Key ID</th>
                <th className="px-4 py-2.5">Owner</th>
                <th className="px-4 py-2.5">Type</th>
                <th className="px-4 py-2.5">Trust Status</th>
                <th className="px-4 py-2.5 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {keys.map((k) => (
                <tr key={k.id}>
                  <td className="px-4 py-2.5">
                    <p className="font-mono text-xs font-semibold text-navy-900">{k.key_id}</p>
                    <p className="font-mono text-[10px] text-slate-400">
                      FP: {k.key_fingerprint.slice(0, 20)}…
                    </p>
                  </td>
                  <td className="px-4 py-2.5 text-xs text-slate-700">{k.owner_name}</td>
                  <td className="px-4 py-2.5 text-xs">
                    {k.is_development_key ? (
                      <span className="rounded bg-blue-100 px-2 py-0.5 font-medium text-blue-800">
                        Dev Key
                      </span>
                    ) : (
                      <span className="rounded bg-navy-100 px-2 py-0.5 font-medium text-navy-900">
                        Prod Key
                      </span>
                    )}
                  </td>
                  <td className="px-4 py-2.5 text-xs">
                    {k.is_trusted && k.is_active ? (
                      <span className="font-semibold text-emerald-700">Trusted &amp; Active</span>
                    ) : (
                      <span className="font-semibold text-amber-800">Untrusted / Inactive</span>
                    )}
                  </td>
                  <td className="px-4 py-2.5 text-right">
                    <button
                      type="button"
                      onClick={() =>
                        void updateSigningKey(k.id, { is_trusted: !k.is_trusted }).then(loadAll)
                      }
                      className="rounded border border-slate-300 px-2.5 py-1 text-xs font-medium hover:bg-slate-100"
                    >
                      {k.is_trusted ? 'Mark Untrusted' : 'Restore Trust'}
                    </button>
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
