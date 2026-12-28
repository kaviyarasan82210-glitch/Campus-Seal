import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  CheckCircle2,
  FileSearch,
  FileText,
  Globe,
  History,
  Lock,
  ScanText,
  ShieldCheck,
  Sparkles,
  Upload,
} from 'lucide-react'
import { fetchHealthStatus } from '../services/api'
import { fetchSystemStatus, type SystemStatus } from '../services/platformApi'

const supportedDocuments = [
  'Mark Sheets',
  'Grade Sheets',
  'Consolidated Mark Sheets',
  'Provisional Certificates',
  'Degree Certificates',
  'Academic Transcripts',
  'Other supported academic PDF documents',
]

const features = [
  {
    icon: Upload,
    title: 'PDF Upload',
    description: 'Upload academic PDF documents securely with file-type and size validation.',
  },
  {
    icon: Lock,
    title: 'Document Integrity Analysis',
    description: 'SHA-256 fingerprinting, metadata inspection, and tampering indicator checks.',
  },
  {
    icon: FileText,
    title: 'PDF Text Extraction',
    description: 'Extracts structured academic details directly from digital PDF documents.',
  },
  {
    icon: ScanText,
    title: 'Local OCR',
    description: 'Processes scanned academic PDFs locally using Tesseract OCR with zero paid APIs.',
  },
  {
    icon: Globe,
    title: 'Official Source Validation',
    description: 'Checks available evidence against public official Anna University sources.',
  },
  {
    icon: ShieldCheck,
    title: 'Verification Reports',
    description: 'Generates downloadable PDF reports explaining each verification result.',
  },
  {
    icon: History,
    title: 'Verification History',
    description: 'Tracks previous verification attempts, processing details, and outcomes.',
  },
  {
    icon: FileSearch,
    title: 'Transparent Statuses',
    description: 'Clearly distinguishes Verified Official, Unverified, and Not Verified outcomes.',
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
    <div className="overflow-x-hidden">
      {/* Hero */}
      <section className="bg-navy-900 text-white">
        <div className="mx-auto grid max-w-6xl gap-8 px-4 py-12 sm:px-6 md:grid-cols-12 md:items-center md:gap-10 md:py-20">
          <div className="min-w-0 md:col-span-7">
            <span className="inline-flex max-w-full items-center gap-2 rounded-full border border-white/20 bg-white/10 px-3.5 py-1 text-xs font-medium tracking-wide">
              <Sparkles className="h-3.5 w-3.5 shrink-0" />
              <span className="truncate">Verify Before You Trust · Anna University</span>
            </span>
            <h1 className="mt-5 break-words text-3xl font-bold leading-tight tracking-tight sm:text-4xl lg:text-5xl">
              Verify Academic Documents with Confidence.
            </h1>
            <p className="mt-4 max-w-2xl text-sm leading-relaxed text-slate-200 sm:text-base lg:text-lg">
              Campus Seal analyses academic PDF documents, checks document integrity,
              extracts document information and validates available evidence against
              official Anna University sources to provide transparent verification results.
            </p>
            <div className="mt-7 flex flex-col gap-3 sm:flex-row sm:flex-wrap">
              <Link
                to="/upload"
                className="inline-flex min-h-[44px] items-center justify-center gap-2 rounded-md bg-white px-6 py-3 text-sm font-bold text-navy-900 shadow-sm hover:bg-navy-50"
              >
                <Upload className="h-4 w-4 shrink-0" />
                Verify a Document
              </Link>
              <Link
                to="/about"
                className="inline-flex min-h-[44px] items-center justify-center gap-2 rounded-md border border-white/30 px-5 py-3 text-sm font-semibold text-white hover:bg-white/10"
              >
                About Campus Seal
              </Link>
            </div>
          </div>

          <div className="min-w-0 md:col-span-5">
            <div className="rounded-2xl border border-white/15 bg-white p-5 text-slate-900 shadow-xl sm:p-6">
              <div className="flex items-center justify-between gap-2 border-b border-slate-200 pb-4">
                <div className="min-w-0">
                  <p className="text-xs font-bold uppercase tracking-wider text-navy-700">
                    Platform Status
                  </p>
                  <p className="text-xs text-slate-500">Academic PDF Verification Engine</p>
                </div>
                {healthy === true ? (
                  <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-emerald-100 px-2.5 py-1 text-xs font-bold text-emerald-800">
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    Online
                  </span>
                ) : healthy === false ? (
                  <span className="shrink-0 rounded-full bg-amber-100 px-2.5 py-1 text-xs font-bold text-amber-900">
                    Offline
                  </span>
                ) : (
                  <span className="shrink-0 rounded-full bg-slate-100 px-2.5 py-1 text-xs text-slate-600">
                    Checking...
                  </span>
                )}
              </div>

              <dl className="mt-4 space-y-2.5 text-sm">
                <div className="flex items-center justify-between gap-2">
                  <dt className="text-slate-600">University</dt>
                  <dd className="text-right font-semibold text-navy-900">Anna University, TN</dd>
                </div>
                <div className="flex items-center justify-between gap-2">
                  <dt className="text-slate-600">Official Sources</dt>
                  <dd className="font-semibold text-navy-900">
                    {sys?.official_sources_count ?? '—'}
                  </dd>
                </div>
                <div className="flex items-center justify-between gap-2">
                  <dt className="text-slate-600">Reference Records</dt>
                  <dd className="font-semibold text-navy-900">
                    {sys?.reference_records_count ?? '—'}
                  </dd>
                </div>
                <div className="flex items-center justify-between gap-2">
                  <dt className="text-slate-600">Local OCR (Tesseract)</dt>
                  <dd className="font-semibold text-navy-900">
                    {sys?.tesseract_ocr_installed ? 'Ready' : 'Not Installed'}
                  </dd>
                </div>
                <div className="flex items-center justify-between gap-2">
                  <dt className="text-slate-600">External AI API Keys</dt>
                  <dd className="font-semibold text-emerald-700">None Required</dd>
                </div>
              </dl>

              <p className="mt-4 rounded-lg bg-navy-50 p-3 text-[11px] leading-relaxed text-navy-900">
                Verification results reflect available evidence and official sources, not
                direct university registrar certification.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Supported Academic Documents */}
      <section className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
        <h2 className="text-xl font-bold tracking-tight text-navy-900 sm:text-2xl">
          Supported Academic Documents
        </h2>
        <div className="mt-5 flex flex-wrap gap-2.5">
          {supportedDocuments.map((doc) => (
            <span
              key={doc}
              className="rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-xs font-medium text-navy-900 shadow-xs sm:text-sm"
            >
              {doc}
            </span>
          ))}
        </div>
      </section>

      {/* Implemented Features */}
      <section className="mx-auto max-w-6xl px-4 pb-16 pt-2 sm:px-6">
        <div className="max-w-2xl">
          <h2 className="text-2xl font-bold tracking-tight text-navy-900 sm:text-3xl">
            Platform Features
          </h2>
          <p className="mt-2 text-sm text-slate-600 sm:text-base">
            Every academic PDF is analysed locally using implemented extraction, OCR, integrity, and official-source checks.
          </p>
        </div>

        <div className="mt-8 grid gap-4 sm:grid-cols-2 sm:gap-6 lg:grid-cols-4">
          {features.map(({ icon: Icon, title, description }) => (
            <div
              key={title}
              className="min-w-0 rounded-xl border border-slate-200 bg-white p-5 shadow-xs transition-shadow hover:shadow-md sm:p-6"
            >
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-navy-100 text-navy-800">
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
