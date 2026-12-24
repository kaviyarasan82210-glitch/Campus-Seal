import { useEffect, useState } from 'react'
import { CheckCircle2, Cpu, Settings, ShieldCheck } from 'lucide-react'
import { useAuth } from '../contexts/AuthContext'
import { fetchSystemStatus, type SystemStatus } from '../services/platformApi'

export function SettingsPage() {
  const { user } = useAuth()
  const [sys, setSys] = useState<SystemStatus | null>(null)

  useEffect(() => {
    void fetchSystemStatus().then(setSys)
  }, [])

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold text-navy-900">
          <Settings className="h-6 w-6 text-navy-700" />
          Account &amp; System Settings
        </h1>
        <p className="text-sm text-slate-600">
          Zero external AI API keys are required or stored by Campus Seal.
        </p>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-6">
        <h2 className="flex items-center gap-2 font-bold text-navy-900">
          <ShieldCheck className="h-5 w-5 text-navy-700" />
          Account Profile
        </h2>
        <dl className="mt-4 grid gap-3 text-sm sm:grid-cols-2">
          <div>
            <dt className="text-xs uppercase text-slate-500">Full Name</dt>
            <dd className="font-semibold text-navy-900">{user?.full_name}</dd>
          </div>
          <div>
            <dt className="text-xs uppercase text-slate-500">Email</dt>
            <dd className="font-semibold text-navy-900">{user?.email}</dd>
          </div>
          <div>
            <dt className="text-xs uppercase text-slate-500">Role</dt>
            <dd className="font-semibold uppercase text-navy-900">{user?.role}</dd>
          </div>
          <div>
            <dt className="text-xs uppercase text-slate-500">Session Security</dt>
            <dd className="font-semibold text-emerald-700">Argon2id + HttpOnly JWT</dd>
          </div>
        </dl>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-6">
        <h2 className="flex items-center gap-2 font-bold text-navy-900">
          <Cpu className="h-5 w-5 text-navy-700" />
          Local Verification Runtime (Zero API Keys)
        </h2>
        <dl className="mt-4 space-y-3 text-sm">
          <div className="flex items-center justify-between border-b border-slate-100 pb-2">
            <dt className="text-slate-600">External AI API Keys Required</dt>
            <dd className="inline-flex items-center gap-1 font-bold text-emerald-700">
              <CheckCircle2 className="h-4 w-4" /> None
            </dd>
          </div>
          <div className="flex items-center justify-between border-b border-slate-100 pb-2">
            <dt className="text-slate-600">Processing Mode</dt>
            <dd className="font-semibold text-navy-900">Local CPU-Only (Sequential Queue)</dd>
          </div>
          <div className="flex items-center justify-between border-b border-slate-100 pb-2">
            <dt className="text-slate-600">LibreOffice Headless Conversion</dt>
            <dd className="font-semibold text-navy-900">
              {sys?.libreoffice_installed ? 'Installed & Ready' : 'Not Installed'}
            </dd>
          </div>
          <div className="flex items-center justify-between">
            <dt className="text-slate-600">Tesseract OCR (Scanned PDFs/Images)</dt>
            <dd className="font-semibold text-navy-900">
              {sys?.tesseract_ocr_installed ? 'Installed & Ready' : 'Not Installed'}
            </dd>
          </div>
        </dl>
        {sys && !sys.tesseract_ocr_installed && (
          <div className="mt-4 rounded-lg bg-amber-50 p-3 text-xs text-amber-900">
            To enable OCR for scanned PDFs and camera photos, install Tesseract OCR locally on Windows:
            <code className="mt-1 block rounded bg-white p-2 font-mono text-[11px] text-navy-900">
              {sys.recommended_ocr_install}
            </code>
          </div>
        )}
      </div>
    </div>
  )
}
