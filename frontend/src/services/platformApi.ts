import { apiClient } from './api'

export interface University {
  id: number
  name: string
  short_code: string
  state: string
  country: string
  official_domain: string
  official_website: string
  known_regulations: string[]
}

export interface OfficialSource {
  id: number
  university_id: number
  url: string
  domain: string
  page_title: string
  source_category: string
  availability_status: string
  http_status: number | null
  extracted_summary: string
  extracted_keywords: string[]
  last_checked_at: string | null
  is_active: boolean
}

export interface UniversityReference {
  id: number
  university_id: number
  ref_type: string
  code: string
  title: string
  regulation: string | null
  semester: string | null
  source_url: string | null
  notes: string
}

export type AuthenticityStatus =
  | 'VERIFIED'
  | 'UNVERIFIED'
  | 'NOT VERIFIED'
  | 'VERIFIED OFFICIAL'
  | 'Verified'
  | 'Partially Verified'
  | 'Suspicious'
  | 'Verification Failed'
  | 'Pending Manual Review'
  | 'Unable to Verify'

export interface VerificationJobStatus {
  job_code: string
  status: 'queued' | 'processing' | 'completed' | 'failed'
  progress_percent: number
  current_step: string
  error_message: string | null
  verification_code: string | null
  filename: string
  created_at: string
  completed_at: string | null
}

export interface EvidenceItem {
  id: number
  category: string
  name: string
  outcome: 'pass' | 'warn' | 'fail' | 'neutral'
  weight: number
  score_delta: number
  details: string
  source_url: string | null
}

export interface VerificationSummary {
  id: number
  verification_code: string
  filename: string
  file_extension: string
  file_size_bytes: number
  sha256_hash: string
  duplicate_of_id: number | null
  malware_scan_status: string
  claimed_university: string
  identified_university: string | null
  document_type: string
  status: AuthenticityStatus
  confidence_score: number
  is_admin_overridden: boolean
  verified_at: string
  has_report: boolean
}

export interface VerificationDetail extends VerificationSummary {
  matched_items: string[]
  mismatched_items: string[]
  suspicious_findings: string[]
  official_source_refs: Array<{
    title: string
    url: string
    category?: string
    availability?: string
    matched_keywords?: string[]
  }>
  metadata_analysis: Record<string, unknown>
  qr_analysis: {
    count: number
    payloads: string[]
    official_matches: string[]
    suspicious_urls: string[]
  }
  signature_summary: Record<string, unknown>
  explanation: string
  evidence: EvidenceItem[]
  extracted_information: {
    extraction_method: string | null
    ocr_used: boolean
    ocr_available: boolean
    ocr_notes: string
    text_char_count: number
    raw_text_preview: string
    university_name: string | null
    logo_detected: boolean
    seal_detected: boolean
    visual_analysis: Record<string, unknown>
    document_title: string | null
    department: string | null
    degree: string | null
    subject_codes: string[]
    regulation: string | null
    semester: string | null
    examination_date: string | null
    academic_year: string | null
    reference_number: string | null
    signatory_info: string | null
    qr_codes: string[]
    urls: string[]
  }
  metadata: {
    author: string | null
    creator_software: string | null
    producer: string | null
    creation_date_raw: string | null
    modification_date_raw: string | null
    page_count: number | null
    embedded_image_count: number
    has_active_content: boolean
    active_content_notes: string
  }
  signature_result: {
    has_embedded_signature: boolean
    has_campusseal_signature: boolean
    signature_valid: boolean | null
    modified_after_signing: boolean | null
    signer_name: string | null
    signing_key_id: string | null
    algorithm: string | null
    notes: string
  }
  reviews: Array<{
    id: number
    status: string
    review_type: string
    user_comment: string
    admin_notes: string
    override_verdict: string | null
    created_at: string
  }>
}

export interface AdminReviewItem {
  id: number
  result_id: number
  verification_code: string
  current_verdict: string
  filename: string
  review_type: string
  status: string
  user_comment: string
  admin_notes: string
  override_verdict: string | null
  created_at: string
  resolved_at: string | null
}

export interface PlatformAnalytics {
  total_verifications: number
  total_documents: number
  open_reviews: number
  average_confidence: number
  verdict_counts: Record<string, number>
  format_counts: Record<string, number>
}

export interface SystemStatus {
  api_keys_required: boolean
  mode: string
  tesseract_ocr_installed: boolean
  tesseract_path: string | null
  libreoffice_installed: boolean
  libreoffice_path: string | null
  official_sources_count: number
  reference_records_count: number
  recommended_ocr_install: string
}

// Auth Register
export async function registerRequest(
  full_name: string,
  email: string,
  password: string,
) {
  const { data } = await apiClient.post('/auth/register', { full_name, email, password })
  return data
}

// Universities & Sources
export async function fetchUniversities(): Promise<University[]> {
  const { data } = await apiClient.get<University[]>('/universities')
  return data
}

export async function fetchOfficialSources(universityId?: number): Promise<OfficialSource[]> {
  const { data } = await apiClient.get<OfficialSource[]>('/sources', {
    params: universityId ? { university_id: universityId } : undefined,
  })
  return data
}

export async function createOfficialSource(payload: {
  university_id: number
  url: string
  page_title: string
  source_category: string
  extracted_summary: string
  extracted_keywords: string[]
}) {
  const { data } = await apiClient.post('/sources', payload)
  return data
}

export async function checkOfficialSourceLive(sourceId: number) {
  const { data } = await apiClient.post(`/sources/${sourceId}/check`)
  return data
}

export async function deleteOfficialSource(sourceId: number) {
  await apiClient.delete(`/sources/${sourceId}`)
}

export async function fetchReferences(universityId?: number): Promise<UniversityReference[]> {
  const { data } = await apiClient.get<UniversityReference[]>('/references', {
    params: universityId ? { university_id: universityId } : undefined,
  })
  return data
}

export async function createReference(payload: {
  university_id: number
  ref_type: string
  code: string
  title: string
  regulation?: string | null
  semester?: string | null
  source_url?: string | null
  notes?: string
}) {
  const { data } = await apiClient.post('/references', payload)
  return data
}

export async function deleteReference(refId: number) {
  await apiClient.delete(`/references/${refId}`)
}

// Document Upload & Verification
export async function fetchSupportedFormats(): Promise<{ extensions: string[]; max_size_mb: number }> {
  const { data } = await apiClient.get('/documents/supported-formats')
  return data
}

export async function submitDocumentForVerification(
  file: File,
  universityId: number | null,
): Promise<{ job_code: string; status: string; progress_percent: number; filename: string }> {
  const formData = new FormData()
  formData.append('file', file)
  if (universityId) formData.append('university_id', String(universityId))
  const { data } = await apiClient.post('/documents/verify', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

export async function fetchJobStatus(jobCode: string): Promise<VerificationJobStatus> {
  const { data } = await apiClient.get<VerificationJobStatus>(`/documents/jobs/${encodeURIComponent(jobCode)}`)
  return data
}

export async function fetchVerificationHistory(params?: {
  status?: string
  search?: string
}): Promise<VerificationSummary[]> {
  const { data } = await apiClient.get<VerificationSummary[]>('/documents/results', { params })
  return data
}

export async function fetchVerificationDetail(code: string): Promise<VerificationDetail> {
  const { data } = await apiClient.get<VerificationDetail>(
    `/documents/results/${encodeURIComponent(code)}`,
  )
  return data
}

export function getVerificationReportUrl(code: string): string {
  const baseURL = import.meta.env.VITE_API_BASE_URL || '/api'
  return `${baseURL}/documents/results/${encodeURIComponent(code)}/report`
}

export async function reportIncorrectVerification(code: string, comment: string) {
  const { data } = await apiClient.post(`/documents/results/${encodeURIComponent(code)}/report-issue`, {
    comment,
  })
  return data
}

// Admin Reviews, Analytics & System Health
export async function fetchAdminReviews(): Promise<AdminReviewItem[]> {
  const { data } = await apiClient.get<AdminReviewItem[]>('/reviews')
  return data
}

export async function resolveAdminReview(
  reviewId: number,
  payload: { status: 'resolved' | 'dismissed'; admin_notes: string; override_verdict?: string | null },
) {
  const { data } = await apiClient.patch(`/reviews/${reviewId}`, payload)
  return data
}

export async function fetchPlatformAnalytics(): Promise<PlatformAnalytics> {
  const { data } = await apiClient.get<PlatformAnalytics>('/analytics')
  return data
}

export async function fetchSystemStatus(): Promise<SystemStatus> {
  const { data } = await apiClient.get<SystemStatus>('/system/status')
  return data
}
