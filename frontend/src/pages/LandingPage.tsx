import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  CheckCircle2,
  FileSearch,
  Globe,
  Lock,
  ShieldCheck,
  Sparkles,
  Upload,
} from 'lucide-react'
import { fetchHealthStatus } from '../services/api'
import { fetchSystemStatus, type SystemStatus } from '../services/platformApi'

const pillars = [
  {
    icon: FileSearch,
    title: 'Multi-Format Extraction & OCR',
    description:
      'PDF, Word, Excel, PowerPoint, OpenDocument, RTF, TXT, and scanned images preprocessed locally with zero external API keys.',
  },
  {
    icon: Globe,
    title: 'Official Anna University Sources',
    description:
      'Compares documents against verified public annauniv.edu portals, regulations (R2021–R2025), and subject codes.',
  },
  {
    icon: Lock,
    title: 'Forensic & Cryptographic Checks',
    description:
      'Inspects metadata, visual seal cues, SHA-256 duplicates, embedded PDF signatures, and RSA-3072 signatures.',
  },
  {
    icon: ShieldCheck,
    title: 'Evidence-Based PDF Reports',
    description:
      'Outputs VERIFIED OFFICIAL, NOT VERIFIED, or UNVERIFIED with a downloadable PDF audit report.',
  },
]

export function LandingPage() {
  const [healthy, setHealthy] = useState<boolean | null>(null)
  const [sys, setSys] = useState<SystemStatus | null>(null)

  useEffect(() => {
    void fetchHealthStatus()
      .then(() => setHealthy(true))
      .catch(() => setHealthy(false))
    void fetchSystemStatus()
      .then(setSys)
      .catch(() => setSys(null))
  }, [])

  return (
    <div>
      {/* Hero */}
      <section className="bg-navy-900 text-white">
        <div className="mx-auto grid max-w-6xl gap-10 px-4 py-16 sm:px-6 md:grid-cols-12 md:items-center md:py-24">
          <div className="md:col-span-7">
            <span className="inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-3.5 py-1 text-xs font-medium tracking-wide">
              <Sparkles className="h-3.5 w-3.5" />
              Verify Before You Trust · Zero API Keys Required
            </span>
            <h1 className="mt-5 text-3xl font-bold leading-tight tracking-tight sm:text-5xl">
              Verify the Authenticity of University Documents.
            </h1>
            <p className="mt-5 max-w-2xl text-base leading-relaxed text-slate-200 sm:text-lg">
              Campus Seal analyzes academic circulars, exam schedules, fee notices,
              syllabi, and certificates using local forensics, official{' '}
              <span className="font-semibold text-white">Anna University</span>{' '}
              source checks, and internal integrity validation.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link
                to="/upload"
                className="inline-flex items-center gap-2 rounded-md bg-white px-6 py-3 text-sm font-bold text-navy-900 shadow-sm hover:bg-navy-50"
              >
                <Upload className="h-4 w-4" />
                Verify a Document
              </Link>
              <Link
                to="/about"
                className="inline-flex items-center gap-2 rounded-md border border-white/30 px-5 py-3 text-sm font-semibold text-white hover:bg-white/10"
              >
                How Verification Works
              </Link>
            </div>
          </div>

          <div className="md:col-span-5">
            <div className="rounded-2xl border border-white/15 bg-white p-6 text-slate-900 shadow-xl">
              <div className="flex items-center justify-between border-b border-slate-200 pb-4">
                <div>
                  <p className="text-xs font-bold uppercase tracking-wider text-navy-700">
                    Platform Status
                  </p>
                  <p className="text-xs text-slate-500">Local CPU-Optimized Engine</p>
                </div>
                {healthy === true ? (
                  <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2.5 py-1 text-xs font-bold text-emerald-800">
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    Online
                  </span>
                ) : healthy === false ? (
                  <span className="rounded-full bg-amber-100 px-2.5 py-1 text-xs font-bold text-amber-900">
                    Offline
                  </span>
                ) : (
                  <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs text-slate-600">
                    Checking...
                  </span>
                )}
              </div>

              <dl className="mt-4 space-y-2.5 text-sm">
                <div className="flex justify-between">
                  <dt className="text-slate-600">Supported University</dt>
                  <dd className="font-semibold text-navy-900">Anna University, TN</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-slate-600">Official Sources Indexed</dt>
                  <dd className="font-semibold text-navy-900">
                    {sys?.official_sources_count ?? '—'}
                  </dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-slate-600">Reference Records</dt>
                  <dd className="font-semibold text-navy-900">
                    {sys?.reference_records_count ?? '—'}
                  </dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-slate-600">External AI API Keys</dt>
                  <dd className="font-semibold text-emerald-700">None Required</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-slate-600">LibreOffice Conversion</dt>
                  <dd className="font-semibold text-navy-900">
                    {sys?.libreoffice_installed ? 'Ready' : 'Optional'}
                  </dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-slate-600">Tesseract OCR</dt>
                  <dd className="font-semibold text-navy-900">
                    {sys?.tesseract_ocr_installed ? 'Ready' : 'Not Installed'}
                  </dd>
                </div>
              </dl>

              <p className="mt-4 rounded-lg bg-navy-50 p-3 text-[11px] leading-relaxed text-navy-900">
                Automated assessment distinguishes evidence-based checks from official
                university certification.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Capabilities */}
      <section className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
        <div className="max-w-2xl">
          <h2 className="text-2xl font-bold tracking-tight text-navy-900 sm:text-3xl">
            Seven Independent Verification Checks
          </h2>
          <p className="mt-2 text-sm text-slate-600 sm:text-base">
            A logo match alone is never treated as proof. Every document is evaluated across text, metadata, visuals, digital signatures, consistency, official sources, and duplicate hashes.
          </p>
        </div>

        <div className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {pillars.map(({ icon: Icon, title, description }) => (
            <div
              key={title}
              className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs transition-shadow hover:shadow-md"
            >
              <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-navy-100 text-navy-800">
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="mt-4 text-base font-semibold text-navy-900">{title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">{description}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}
