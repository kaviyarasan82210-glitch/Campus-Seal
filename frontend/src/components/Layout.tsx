import { useState } from 'react'
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom'
import {
  BarChart3,
  ClipboardCheck,
  FileSearch,
  Globe,
  History,
  Info,
  LayoutDashboard,
  LogOut,
  Menu,
  Settings,
  ShieldCheck,
  Upload,
  Users,
  X,
} from 'lucide-react'
import { dashboardPathForRole, useAuth } from '../contexts/AuthContext'

export function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [sidebarOpen, setSidebarOpen] = useState(false)

  async function handleLogout() {
    await logout()
    navigate('/login')
  }

  const navItems = user
    ? [
        { to: dashboardPathForRole(user.role), label: user.role === 'admin' ? 'Admin Dashboard' : 'Dashboard', icon: LayoutDashboard, show: true },
        { to: '/upload', label: 'Verify Document', icon: Upload, show: true },
        { to: '/history', label: 'Verification History', icon: History, show: true },
        { to: '/admin/reviews', label: 'Manual Reviews', icon: ClipboardCheck, show: user.role === 'admin' },
        { to: '/admin/sources', label: 'Official Sources', icon: Globe, show: user.role === 'admin' },
        { to: '/admin/users', label: 'User Management', icon: Users, show: user.role === 'admin' },
        { to: '/admin/analytics', label: 'Analytics', icon: BarChart3, show: user.role === 'admin' },
        { to: '/settings', label: 'Settings', icon: Settings, show: true },
        { to: '/about', label: 'About Campus Seal', icon: Info, show: true },
      ].filter((item) => item.show)
    : []

  if (user) {
    return (
      <div className="flex min-h-screen bg-slate-50 text-slate-900">
        <aside className="hidden w-64 shrink-0 flex-col bg-navy-900 text-white lg:flex">
          <div className="flex items-center gap-3 border-b border-white/10 px-5 py-5">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-white/10 ring-1 ring-white/20">
              <ShieldCheck className="h-6 w-6 text-white" />
            </div>
            <div className="leading-tight">
              <span className="block text-base font-bold tracking-tight">Campus Seal</span>
              <span className="block text-[11px] text-slate-300">Verify Before You Trust.</span>
            </div>
          </div>

          <nav className="flex-1 space-y-1 px-3 py-4" aria-label="Sidebar">
            {navItems.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                end={to === '/admin'}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-white text-navy-900 shadow-xs'
                      : 'text-slate-100 hover:bg-white/10'
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                {label}
              </NavLink>
            ))}
          </nav>

          <div className="border-t border-white/10 p-4">
            <div className="mb-3 rounded-lg bg-white/10 p-3 text-xs">
              <p className="truncate font-semibold text-white">{user.full_name}</p>
              <p className="truncate text-slate-300">{user.email}</p>
              <span className="mt-1.5 inline-block rounded bg-white/15 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-slate-100">
                {user.role}
              </span>
            </div>
            <button
              type="button"
              onClick={() => void handleLogout()}
              className="flex w-full items-center justify-center gap-2 rounded-lg border border-white/25 px-3 py-2 text-xs font-semibold text-white hover:bg-white/10"
            >
              <LogOut className="h-4 w-4" />
              Sign Out
            </button>
          </div>
        </aside>

        {sidebarOpen && (
          <div className="fixed inset-0 z-50 flex lg:hidden">
            <div className="fixed inset-0 bg-navy-950/60" onClick={() => setSidebarOpen(false)} />
            <aside className="relative z-10 flex w-64 flex-col bg-navy-900 text-white shadow-xl">
              <div className="flex items-center justify-between border-b border-white/10 px-4 py-4">
                <div className="flex items-center gap-2">
                  <ShieldCheck className="h-6 w-6" />
                  <span className="font-bold">Campus Seal</span>
                </div>
                <button type="button" onClick={() => setSidebarOpen(false)} aria-label="Close menu">
                  <X className="h-5 w-5" />
                </button>
              </div>
              <nav className="flex-1 space-y-1 p-3">
                {navItems.map(({ to, label, icon: Icon }) => (
                  <NavLink
                    key={to}
                    to={to}
                    end={to === '/admin'}
                    onClick={() => setSidebarOpen(false)}
                    className={({ isActive }) =>
                      `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium ${
                        isActive ? 'bg-white text-navy-900' : 'text-slate-100 hover:bg-white/10'
                      }`
                    }
                  >
                    <Icon className="h-4 w-4" />
                    {label}
                  </NavLink>
                ))}
              </nav>
              <div className="border-t border-white/10 p-4">
                <button
                  type="button"
                  onClick={() => void handleLogout()}
                  className="flex w-full items-center justify-center gap-2 rounded-lg border border-white/25 px-3 py-2 text-xs font-semibold text-white"
                >
                  <LogOut className="h-4 w-4" />
                  Sign Out
                </button>
              </div>
            </aside>
          </div>
        )}

        <div className="flex min-w-0 flex-1 flex-col overflow-x-hidden">
          <header className="flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3 lg:hidden">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open menu"
              className="rounded-md p-1.5 text-navy-900 hover:bg-slate-100"
            >
              <Menu className="h-5 w-5" />
            </button>
            <span className="font-bold text-navy-900">Campus Seal</span>
            <Link to="/upload" className="rounded bg-navy-900 px-2.5 py-1 text-xs font-semibold text-white">
              Verify
            </Link>
          </header>

          <main className="flex-1 p-4 sm:p-6 lg:p-8">
            <div className="mx-auto max-w-6xl">
              <Outlet />
            </div>
          </main>
        </div>
      </div>
    )
  }

  const publicLinks = [
    { to: '/', label: 'Home' },
    { to: '/upload', label: 'Verify Document' },
    { to: '/about', label: 'About' },
    { to: '/login', label: 'Sign In' },
  ]

  return (
    <div className="flex min-h-screen flex-col bg-slate-50 text-slate-900">
      <header className="sticky top-0 z-30 border-b border-navy-800 bg-navy-900 text-white shadow-sm">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3.5 sm:px-6">
          <Link to="/" className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-white/10 ring-1 ring-white/20">
              <ShieldCheck className="h-6 w-6 text-white" />
            </div>
            <div className="leading-tight">
              <span className="block text-lg font-bold tracking-tight">Campus Seal</span>
              <span className="block text-[11px] text-slate-200/90">Verify Before You Trust.</span>
            </div>
          </Link>

          <nav className="hidden items-center gap-1.5 md:flex" aria-label="Primary">
            {publicLinks.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                className={({ isActive }) =>
                  `rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                    isActive ? 'bg-white text-navy-900' : 'text-slate-100 hover:bg-white/10'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
            <Link
              to="/register"
              className="ml-1 inline-flex items-center gap-1.5 rounded-md border border-white/30 bg-white/10 px-3 py-2 text-sm font-semibold text-white hover:bg-white/20"
            >
              Create Account
            </Link>
          </nav>

          <button
            type="button"
            onClick={() => setSidebarOpen((o) => !o)}
            className="rounded-md p-2 text-slate-100 hover:bg-white/10 md:hidden"
            aria-label="Toggle navigation"
          >
            {sidebarOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>

        {sidebarOpen && (
          <nav className="border-t border-white/10 bg-navy-950 px-4 py-3 md:hidden">
            <div className="flex flex-col gap-1">
              {publicLinks.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === '/'}
                  onClick={() => setSidebarOpen(false)}
                  className={({ isActive }) =>
                    `rounded-md px-3 py-2 text-sm font-medium ${
                      isActive ? 'bg-white text-navy-900' : 'text-slate-100 hover:bg-white/10'
                    }`
                  }
                >
                  {item.label}
                </NavLink>
              ))}
              <Link
                to="/register"
                onClick={() => setSidebarOpen(false)}
                className="mt-1 rounded-md border border-white/25 px-3 py-2 text-center text-sm font-semibold text-white"
              >
                Create Account
              </Link>
            </div>
          </nav>
        )}
      </header>

      <main className="flex-1">
        <Outlet />
      </main>

      <footer className="border-t border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-2 px-4 py-6 text-center text-xs text-slate-600 sm:flex-row sm:px-6 sm:text-left">
          <div className="flex items-center gap-2 font-semibold text-navy-900">
            <FileSearch className="h-4 w-4 shrink-0 text-navy-700" />
            Campus Seal — Verify Before You Trust
          </div>
          <p>Academic PDF Document Verification Platform · Anna University, Tamil Nadu</p>
        </div>
      </footer>
    </div>
  )
}
