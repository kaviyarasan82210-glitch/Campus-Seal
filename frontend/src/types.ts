export type UserRole = 'admin' | 'faculty' | 'student'

export type CircularStatus =
  | 'draft'
  | 'pending_approval'
  | 'approved'
  | 'published'
  | 'revoked'

export type VerificationVerdict =
  | 'AUTHENTIC'
  | 'TAMPERED'
  | 'UNTRUSTED SIGNER'
  | 'REVOKED'
  | 'INVALID DOCUMENT'

export interface HealthResponse {
  status: string
  service: string
  environment: string
  database: string
  timestamp: string
}

export interface Department {
  id: number
  name: string
  code: string
  created_at: string
}

export interface User {
  id: number
  full_name: string
  email: string
  role: UserRole
  department_id: number | null
  department_name: string | null
  can_publish: boolean
  is_active: boolean
  created_at: string
}

export interface AuthResponse {
  access_token: string
  token_type: string
  user: User
}

export interface SigningKey {
  id: number
  key_id: string
  owner_user_id: number
  owner_name: string
  algorithm: string
  public_key_pem: string
  key_fingerprint: string
  is_development_key: boolean
  is_trusted: boolean
  is_active: boolean
  created_at: string
}

export interface Circular {
  id: number
  circular_code: string
  title: string
  description: string
  category: string
  department_id: number
  department_name: string
  created_by_id: number
  creator_name: string
  approved_by_name: string | null
  published_by_name: string | null
  original_filename: string
  file_size_bytes: number
  sha256_hash: string
  version: number
  parent_circular_id: number | null
  status: CircularStatus
  issue_date: string
  expiry_date: string | null
  is_signed: boolean
  signing_key_id: string | null
  signed_by_name: string | null
  signature_algorithm: string | null
  signed_at: string | null
  revocation_reason: string | null
  revoked_at: string | null
  verification_url: string
  created_at: string
  approved_at: string | null
  published_at: string | null
}

export interface VerificationResult {
  result: VerificationVerdict
  message: string
  signature_valid: boolean | null
  uploaded_sha256: string | null
  circular_code: string | null
  title: string | null
  department_name: string | null
  publisher_name: string | null
  category: string | null
  issue_date: string | null
  published_at: string | null
  expiry_date: string | null
  status: CircularStatus | null
  signing_key_id: string | null
  key_fingerprint: string | null
  signature_algorithm: string | null
  is_trusted_key: boolean | null
  is_revoked: boolean
  revocation_reason: string | null
  revoked_at: string | null
  verification_url: string | null
}

export interface DashboardStats {
  total_circulars: number
  published_circulars: number
  pending_approval: number
  draft_circulars: number
  revoked_circulars: number
  total_users: number
  total_faculty: number
  total_students: number
  trusted_keys: number
  verification_counts: Record<string, number>
  recent_verifications: Array<{
    id: number
    circular_code: string
    method: string
    result: string
    verified_at: string
  }>
}

export interface AuditLog {
  id: number
  actor_user_id: number | null
  actor_email: string
  action: string
  target_type: string
  target_id: string
  details: string
  created_at: string
}
