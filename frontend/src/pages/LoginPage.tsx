import { type FormEvent, useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { ArrowLeft, Info, Lock, Mail, ShieldCheck } from 'lucide-react'
import { dashboardPathForRole, useAuth } from '../contexts/AuthContext'
import { getApiErrorMessage } from '../services/api'

export function LoginPage() {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  if (user) {
    return <Navigate to={dashboardPathForRole(user.role)} replace />
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      const signedIn = await login(email, password)
      navigate(dashboardPathForRole(signedIn.role), { replace: true })
    } catch (err) {
      setError(getApiErrorMessage(err, 'Unable to sign in. Check your credentials.'))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="mx-auto flex max-w-6xl items-center justify-center px-4 py-12 sm:px-6 md:py-16">
      <div className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-navy-900 text-white">
            <ShieldCheck className="h-6 w-6" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-navy-900">University Portal Login</h1>
            <p className="text-xs text-slate-500">Admin, Faculty, and Student access</p>
          </div>
        </div>

        <form className="mt-6 space-y-4" onSubmit={(e) => void handleSubmit(e)}>
          <div>
            <label htmlFor="email" className="block text-sm font-medium text-slate-700">
              University Email
            </label>
            <div className="relative mt-1">
              <Mail
                className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400"
                aria-hidden="true"
              />
              <input
                id="email"
                name="email"
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder="name@campusseal.edu"
                className="w-full rounded-md border border-slate-300 py-2 pr-3 pl-9 text-sm text-slate-900 focus:border-navy-700 focus:outline-none focus:ring-2 focus:ring-navy-700/20"
              />
            </div>
          </div>

          <div>
            <label htmlFor="password" className="block text-sm font-medium text-slate-700">
              Password
            </label>
            <div className="relative mt-1">
              <Lock
                className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400"
                aria-hidden="true"
              />
              <input
                id="password"
                name="password"
                type="password"
                required
                autoComplete="current-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder="Enter your password"
                className="w-full rounded-md border border-slate-300 py-2 pr-3 pl-9 text-sm text-slate-900 focus:border-navy-700 focus:outline-none focus:ring-2 focus:ring-navy-700/20"
              />
            </div>
          </div>

          {error && (
            <p
              role="alert"
              className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs font-medium text-red-800"
            >
              {error}
            </p>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-md bg-navy-900 px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-navy-800 disabled:opacity-60"
          >
            {submitting ? 'Signing in...' : 'Sign In'}
          </button>
        </form>

        <div className="mt-5 flex items-start gap-2 rounded-lg border border-navy-100 bg-navy-50 p-3 text-xs leading-relaxed text-navy-900">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-navy-700" aria-hidden="true" />
          <p>
            Passwords are verified server-side with <strong>Argon2id</strong> and
            sessions use signed <strong>HttpOnly</strong> cookies. For local
            demonstration accounts, see <code>sample_data/DEMO_ACCOUNTS.md</code>.
          </p>
        </div>

        <div className="mt-6 flex items-center justify-between border-t border-slate-200 pt-4 text-xs">
          <Link
            to="/"
            className="inline-flex items-center gap-1.5 font-medium text-navy-700 hover:text-navy-900"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Back to Home
          </Link>
          <Link to="/register" className="font-semibold text-navy-700 hover:underline">
            Create Account
          </Link>
        </div>
      </div>
    </div>
  )
}
