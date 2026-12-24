import { render, screen } from '@testing-library/react'
import { vi } from 'vitest'
import App from './App'

vi.mock('./services/api', () => ({
  apiClient: { get: vi.fn(), post: vi.fn(), patch: vi.fn(), delete: vi.fn() },
  fetchHealthStatus: vi.fn().mockResolvedValue({
    status: 'ok',
    service: 'CampusSeal',
    environment: 'test',
    database: 'connected',
    timestamp: '2026-12-23T00:00:00+00:00',
  }),
  fetchCurrentUser: vi.fn().mockRejectedValue(new Error('Not signed in')),
  loginRequest: vi.fn(),
  logoutRequest: vi.fn(),
  getApiErrorMessage: (_err: unknown, fallback: string) => fallback,
}))

vi.mock('./services/platformApi', () => ({
  registerRequest: vi.fn(),
  fetchSystemStatus: vi.fn().mockResolvedValue({
    api_keys_required: false,
    mode: 'local_cpu_only',
    tesseract_ocr_installed: false,
    tesseract_path: null,
    libreoffice_installed: true,
    libreoffice_path: 'C:\\Program Files\\LibreOffice\\program\\soffice.exe',
    official_sources_count: 5,
    reference_records_count: 14,
    recommended_ocr_install: 'winget install UB-Mannheim.TesseractOCR',
  }),
}))

describe('Campus Seal portal', () => {
  it('renders the landing page with zero-API-key status and primary action', async () => {
    render(<App />)

    expect(
      screen.getByRole('heading', {
        name: /verify the authenticity of university documents/i,
      }),
    ).toBeInTheDocument()

    expect(await screen.findByText(/none required/i)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /verify a document/i })).toBeInTheDocument()
  })
})
