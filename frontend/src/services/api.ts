import axios from 'axios'
import type {
  AuditLog,
  AuthResponse,
  Circular,
  DashboardStats,
  Department,
  HealthResponse,
  SigningKey,
  User,
  UserRole,
} from '../types'

const baseURL = import.meta.env.VITE_API_BASE_URL || '/api'

export const apiClient = axios.create({
  baseURL,
  timeout: 15000,
  withCredentials: true,
  headers: {
    Accept: 'application/json',
  },
})

export function getApiErrorMessage(err: unknown, fallback = 'Request failed.'): string {
  if (axios.isAxiosError(err)) {
    const detail = err.response?.data?.detail
    if (typeof detail === 'string') return detail
    if (err.message) return err.message
  }
  return fallback
}

// Health
export async function fetchHealthStatus(): Promise<HealthResponse> {
  const { data } = await apiClient.get<HealthResponse>('/health')
  return data
}

// Auth
export async function loginRequest(email: string, password: string): Promise<AuthResponse> {
  const { data } = await apiClient.post<AuthResponse>('/auth/login', { email, password })
  return data
}

export async function logoutRequest(): Promise<void> {
  await apiClient.post('/auth/logout')
}

export async function fetchCurrentUser(): Promise<User> {
  const { data } = await apiClient.get<User>('/auth/me')
  return data
}

// Departments & Users
export async function fetchDepartments(): Promise<Department[]> {
  const { data } = await apiClient.get<Department[]>('/departments')
  return data
}

export async function createDepartment(name: string, code: string): Promise<Department> {
  const { data } = await apiClient.post<Department>('/departments', { name, code })
  return data
}

export async function fetchUsers(): Promise<User[]> {
  const { data } = await apiClient.get<User[]>('/users')
  return data
}

export async function createUser(payload: {
  full_name: string
  email: string
  password: string
  role: UserRole
  department_id: number | null
  can_publish: boolean
}): Promise<User> {
  const { data } = await apiClient.post<User>('/users', payload)
  return data
}

export async function updateUser(
  userId: number,
  payload: {
    department_id?: number | null
    can_publish?: boolean
    is_active?: boolean
  },
): Promise<User> {
  const { data } = await apiClient.patch<User>(`/users/${userId}`, payload)
  return data
}

// Signing Keys
export async function fetchSigningKeys(): Promise<SigningKey[]> {
  const { data } = await apiClient.get<SigningKey[]>('/keys')
  return data
}

export async function generateSigningKey(ownerUserId?: number): Promise<SigningKey> {
  const { data } = await apiClient.post<SigningKey>('/keys', {
    owner_user_id: ownerUserId ?? null,
    is_development_key: true,
  })
  return data
}

export async function updateSigningKey(
  keyId: number,
  payload: { is_trusted?: boolean; is_active?: boolean },
): Promise<SigningKey> {
  const { data } = await apiClient.patch<SigningKey>(`/keys/${keyId}`, payload)
  return data
}

// Circulars
export async function fetchCirculars(params?: {
  search?: string
  department_id?: number | ''
  category?: string
  status?: string
}): Promise<Circular[]> {
  const clean: Record<string, string | number> = {}
  if (params?.search) clean.search = params.search
  if (params?.department_id) clean.department_id = params.department_id
  if (params?.category) clean.category = params.category
  if (params?.status) clean.status = params.status
  const { data } = await apiClient.get<Circular[]>('/circulars', { params: clean })
  return data
}

export async function createCircular(formData: FormData): Promise<Circular> {
  const { data } = await apiClient.post<Circular>('/circulars', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

export async function submitCircular(id: number): Promise<Circular> {
  const { data } = await apiClient.post<Circular>(`/circulars/${id}/submit`)
  return data
}

export async function approveCircular(id: number): Promise<Circular> {
  const { data } = await apiClient.post<Circular>(`/circulars/${id}/approve`)
  return data
}

export async function signCircular(id: number, signingKeyId?: string): Promise<Circular> {
  const { data } = await apiClient.post<Circular>(`/circulars/${id}/sign`, {
    signing_key_id: signingKeyId ?? null,
  })
  return data
}

export async function publishCircular(id: number): Promise<Circular> {
  const { data } = await apiClient.post<Circular>(`/circulars/${id}/publish`)
  return data
}

export async function revokeCircular(id: number, reason: string): Promise<Circular> {
  const { data } = await apiClient.post<Circular>(`/circulars/${id}/revoke`, { reason })
  return data
}

export function getCircularDownloadUrl(id: number): string {
  return `${baseURL}/circulars/${id}/download`
}

// Stats & Audit Logs
export async function fetchDashboardStats(): Promise<DashboardStats> {
  const { data } = await apiClient.get<DashboardStats>('/dashboard/stats')
  return data
}

export async function fetchAuditLogs(action?: string): Promise<AuditLog[]> {
  const { data } = await apiClient.get<AuditLog[]>('/audit-logs', {
    params: action ? { action, limit: 200 } : { limit: 200 },
  })
  return data
}
