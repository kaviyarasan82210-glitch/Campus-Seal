import { type FormEvent, useEffect, useState } from 'react'
import { UserPlus, Users } from 'lucide-react'
import {
  createUser,
  fetchUsers,
  getApiErrorMessage,
  updateUser,
} from '../services/api'
import type { User, UserRole } from '../types'

export function AdminUsersPage() {
  const [users, setUsers] = useState<User[]>([])
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState<UserRole>('student')
  const [msg, setMsg] = useState<string | null>(null)

  async function load() {
    setUsers(await fetchUsers())
  }

  useEffect(() => {
    void load()
  }, [])

  async function handleCreate(e: FormEvent) {
    e.preventDefault()
    setMsg(null)
    try {
      await createUser({
        full_name: fullName,
        email,
        password,
        role,
        department_id: null,
        can_publish: role === 'admin',
      })
      setFullName('')
      setEmail('')
      setPassword('')
      setMsg('User created successfully.')
      await load()
    } catch (err) {
      setMsg(getApiErrorMessage(err, 'Failed to create user.'))
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold text-navy-900">
          <Users className="h-6 w-6 text-navy-700" />
          User Management
        </h1>
        <p className="text-sm text-slate-600">
          Manage registered user accounts, roles, and active status.
        </p>
      </div>

      <form onSubmit={(e) => void handleCreate(e)} className="grid gap-3 rounded-xl border border-slate-200 bg-white p-5 sm:grid-cols-5">
        <input required value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="Full name" className="rounded border border-slate-300 px-3 py-2 text-xs" />
        <input required type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email" className="rounded border border-slate-300 px-3 py-2 text-xs" />
        <input required type="password" minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Password (8+)" className="rounded border border-slate-300 px-3 py-2 text-xs" />
        <select value={role} onChange={(e) => setRole(e.target.value as UserRole)} className="rounded border border-slate-300 px-2 py-2 text-xs">
          <option value="student">Student / Public</option>
          <option value="faculty">Faculty</option>
          <option value="admin">Admin</option>
        </select>
        <button type="submit" className="inline-flex items-center justify-center gap-1.5 rounded bg-navy-900 px-3 py-2 text-xs font-semibold text-white">
          <UserPlus className="h-3.5 w-3.5" /> Create
        </button>
      </form>

      {msg && <p className="text-xs font-medium text-navy-900">{msg}</p>}

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-slate-200 bg-navy-50 text-xs uppercase text-navy-900">
            <tr>
              <th className="px-4 py-3">Name</th>
              <th className="px-4 py-3">Email</th>
              <th className="px-4 py-3">Role</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {users.map((u) => (
              <tr key={u.id}>
                <td className="px-4 py-2.5 font-semibold text-navy-900">{u.full_name}</td>
                <td className="px-4 py-2.5 text-xs text-slate-600">{u.email}</td>
                <td className="px-4 py-2.5 text-xs font-semibold uppercase">{u.role}</td>
                <td className="px-4 py-2.5 text-xs">
                  {u.is_active ? (
                    <span className="text-emerald-700 font-semibold">Active</span>
                  ) : (
                    <span className="text-red-700 font-semibold">Disabled</span>
                  )}
                </td>
                <td className="px-4 py-2.5 text-right">
                  <button
                    type="button"
                    onClick={() => void updateUser(u.id, { is_active: !u.is_active }).then(load)}
                    className="rounded border border-slate-300 px-2.5 py-1 text-xs font-medium hover:bg-slate-100"
                  >
                    {u.is_active ? 'Disable' : 'Activate'}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
