import {
  AlertTriangle,
  CheckCircle2,
  FileWarning,
  ShieldAlert,
  ShieldX,
} from 'lucide-react'
import type { CircularStatus, VerificationVerdict } from '../types'

export function VerdictBadge({ verdict }: { verdict: VerificationVerdict }) {
  switch (verdict) {
    case 'AUTHENTIC':
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-100 px-3 py-1 text-xs font-bold tracking-wide text-emerald-800 ring-1 ring-emerald-300">
          <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
          AUTHENTIC
        </span>
      )
    case 'TAMPERED':
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full bg-red-100 px-3 py-1 text-xs font-bold tracking-wide text-red-800 ring-1 ring-red-300">
          <ShieldX className="h-3.5 w-3.5" aria-hidden="true" />
          TAMPERED
        </span>
      )
    case 'INVALID DOCUMENT':
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full bg-red-100 px-3 py-1 text-xs font-bold tracking-wide text-red-800 ring-1 ring-red-300">
          <FileWarning className="h-3.5 w-3.5" aria-hidden="true" />
          INVALID DOCUMENT
        </span>
      )
    case 'REVOKED':
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-100 px-3 py-1 text-xs font-bold tracking-wide text-amber-900 ring-1 ring-amber-300">
          <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
          REVOKED
        </span>
      )
    case 'UNTRUSTED SIGNER':
    default:
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-100 px-3 py-1 text-xs font-bold tracking-wide text-amber-900 ring-1 ring-amber-300">
          <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
          UNTRUSTED SIGNER
        </span>
      )
  }
}

export function StatusBadge({ status }: { status: CircularStatus }) {
  const styles: Record<CircularStatus, { label: string; cls: string }> = {
    draft: { label: 'Draft', cls: 'bg-slate-100 text-slate-700 ring-slate-300' },
    pending_approval: {
      label: 'Pending Approval',
      cls: 'bg-blue-100 text-blue-800 ring-blue-300',
    },
    approved: {
      label: 'Approved',
      cls: 'bg-indigo-100 text-indigo-800 ring-indigo-300',
    },
    published: {
      label: 'Published',
      cls: 'bg-emerald-100 text-emerald-800 ring-emerald-300',
    },
    revoked: {
      label: 'Revoked',
      cls: 'bg-amber-100 text-amber-900 ring-amber-300',
    },
  }
  const s = styles[status]
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ring-1 ${s.cls}`}
    >
      {s.label}
    </span>
  )
}
