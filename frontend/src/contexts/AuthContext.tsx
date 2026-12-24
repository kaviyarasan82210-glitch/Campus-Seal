import { createContext, type ReactNode, useContext, useEffect, useState } from 'react'
import { fetchCurrentUser, loginRequest, logoutRequest } from '../services/api'
import { registerRequest } from '../services/platformApi'
import type { User } from '../types'

interface AuthContextValue {
  user: User | null
  loading: boolean
  login: (email: string, password: string) => Promise<User>
  register: (fullName: string, email: string, password: string) => Promise<User>
  logout: () => Promise<void>
  refreshUser: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  async function refreshUser() {
    try {
      const me = await fetchCurrentUser()
      setUser(me)
    } catch {
      setUser(null)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void refreshUser()
  }, [])

  async function login(email: string, password: string): Promise<User> {
    const response = await loginRequest(email, password)
    setUser(response.user)
    return response.user
  }

  async function register(fullName: string, email: string, password: string): Promise<User> {
    const response = await registerRequest(fullName, email, password)
    setUser(response.user)
    return response.user
  }

  async function logout(): Promise<void> {
    try {
      await logoutRequest()
    } finally {
      setUser(null)
    }
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside an AuthProvider')
  return ctx
}

export function dashboardPathForRole(role: User['role']): string {
  if (role === 'admin') return '/admin'
  return '/dashboard'
}
