import { AlertTriangle, FileText, Globe, History, Lock, ScanText, ShieldCheck, Upload } from 'lucide-react'

const features = [
  {
    icon: Upload,
    title: 'PDF Upload',
    text: 'Accepts Mark Sheets, Grade Sheets, Consolidated Mark Sheets, Provisional Certificates, Degree Certificates, Academic Transcripts, and other supported academic PDF documents.',
  },
  {
    icon: Lock,
    title: 'Document Integrity Analysis',
    text: 'Computes SHA-256 fingerprints, inspects document metadata, detects duplicate uploads, and checks for tampering indicators.',
  },
  {
    icon: FileText,
    title: 'PDF Text Extraction',
    text: 'Extracts structured academic details directly from digital PDFs without relying on paid external AI APIs.',
  },
  {
    icon: ScanText,
    title: 'Local OCR',
    text: 'Uses local Tesseract OCR to extract text from scanned PDF pages and document images with image preprocessing.',
  },
  {
    icon: Globe,
    title: 'Official Source Validation',
    text: 'Compares extracted details against publicly accessible official Anna University sources and reference records.',
  },
  {
    icon: ShieldCheck,
    title: 'Verification Reports & History',
    text: 'Generates downloadable PDF verification reports and records processing details and outcomes in verification history.',
  },
]

export function AboutPage() {
  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-8 sm:space-y-8 sm:px-6 sm:py-10">
      <div className="rounded-xl bg-navy-900 p-6 text-white sm:p-8">
        <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">About Campus Seal</h1>
        <p className="mt-3 max-w-3xl text-sm leading-relaxed text-slate-200 sm:text-base">
          Campus Seal is an academic PDF document verification platform designed to help
          students and institutions analyse academic documents, identify document integrity
          issues and validate available official university evidence.
        </p>
      </div>

      <div className="grid gap-4 sm:gap-5 md:grid-cols-2">
        {features.map(({ icon: Icon, title, text }) => (
          <div key={title} className="min-w-0 rounded-xl border border-slate-200 bg-white p-5 shadow-xs sm:p-6">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-navy-100 text-navy-800">
              <Icon className="h-5 w-5" />
            </div>
            <h2 className="mt-4 text-base font-semibold text-navy-900 sm:text-lg">{title}</h2>
            <p className="mt-2 text-sm leading-relaxed text-slate-600">{text}</p>
          </div>
        ))}
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5 sm:p-6">
        <h2 className="text-lg font-bold text-navy-900">Verification Status Guide</h2>
        <div className="mt-4 grid gap-3 text-sm sm:grid-cols-3">
          <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-4">
            <p className="font-bold text-emerald-800">VERIFIED OFFICIAL</p>
            <p className="mt-1 text-xs leading-relaxed text-emerald-900">
              Used only when sufficient genuine official evidence confirms document authenticity.
            </p>
          </div>
          <div className="rounded-lg border border-amber-200 bg-amber-50 p-4">
            <p className="font-bold text-amber-900">UNVERIFIED</p>
            <p className="mt-1 text-xs leading-relaxed text-amber-900">
              Processing completed successfully, but sufficient official evidence is unavailable. Does not mean the document is fake.
            </p>
          </div>
          <div className="rounded-lg border border-red-200 bg-red-50 p-4">
            <p className="font-bold text-red-800">NOT VERIFIED</p>
            <p className="mt-1 text-xs leading-relaxed text-red-900">
              A genuine technical or processing failure prevented verification from completing, or integrity/signature validation explicitly failed.
            </p>
          </div>
        </div>
      </div>

      <div className="flex items-start gap-3 rounded-xl border border-slate-200 bg-white p-5 text-sm text-slate-700">
        <History className="mt-0.5 h-5 w-5 shrink-0 text-navy-700" />
        <p className="text-xs leading-relaxed sm:text-sm">
          <strong>Supported University:</strong> Anna University, Tamil Nadu, India. All processing runs locally without requiring paid external AI or OCR API keys.
        </p>
      </div>

      <div className="flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50 p-5 text-sm text-amber-950">
        <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" />
        <p className="text-xs leading-relaxed sm:text-sm">
          <strong>Important Notice:</strong> Automated verification provides transparent evidence-based assessment and does not replace direct confirmation from the university&apos;s Controller of Examinations or Registrar when legally required.
        </p>
      </div>
    </div>
  )
}
