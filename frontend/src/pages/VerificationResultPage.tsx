import { type FormEvent, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  AlertTriangle,
  CheckCircle2,
  Download,
  ExternalLink,
  Flag,
  ShieldX,
} from 'lucide-react'
import { getApiErrorMessage } from '../services/api'
import {
  fetchVerificationDetail,
  getVerificationReportUrl,
  reportIncorrectVerification,
  type VerificationDetail,
} from '../services/platformApi'

export function VerificationResultPage() {
  const { verificationId } = useParams()
  const [data, setData] = useState<VerificationDetail | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [comment, setComment] = useState('')
  const [reportMsg, setReportMsg] = useState<string | null>(null)

  useEffect(() => {
    if (!verificationId) return
    void fetchVerificationDetail(verificationId)
      .then(setData)
      .catch((err) => setError(getApiErrorMessage(err, 'Verification record not found.')))
  }, [verificationId])

  async function submitDispute(e: FormEvent) {
    e.preventDefault()
    if (!verificationId || comment.trim().length < 5) return
    try {
      await reportIncorrectVerification(verificationId, comment.trim())
      setComment('')
      setReportMsg('Thank you — this verification has been flagged for administrator manual review.')
    } catch (err) {
      setReportMsg(getApiErrorMessage(err, 'Could not submit report.'))
    }
  }

  if (error) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-12">
        <div className="rounded-xl border border-red-200 bg-red-50 p-6 text-red-900">
          <p className="font-bold">Could not load verification result</p>
          <p className="mt-1 text-sm">{error}</p>
          <Link to="/upload" className="mt-4 inline-block rounded bg-navy-900 px-4 py-2 text-xs font-semibold text-white">
            Verify Another Document
          </Link>
        </div>
      </div>
    )
  }

  if (!data) {
    return (
      <div className="py-16 text-center text-sm text-slate-600">
        Loading verification report...
      </div>
    )
  }

  const theme =
    data.status === 'VERIFIED' || data.status === 'VERIFIED OFFICIAL' || data.status === 'Verified'
      ? { bg: 'bg-emerald-700', soft: 'bg-emerald-50 border-emerald-200 text-emerald-900', Icon: CheckCircle2 }
      : data.status === 'NOT VERIFIED' || data.status === 'Verification Failed' || data.status === 'Suspicious'
        ? { bg: 'bg-red-700', soft: 'bg-red-50 border-red-200 text-red-900', Icon: ShieldX }
        : { bg: 'bg-amber-600', soft: 'bg-amber-50 border-amber-200 text-amber-950', Icon: AlertTriangle }

  const StatusIcon = theme.Icon
  const ext = data.extracted_information

  const statusSummary =
    data.status === 'VERIFIED' || data.status === 'VERIFIED OFFICIAL' || data.status === 'Verified'
      ? 'Document authenticity successfully confirmed using trustworthy evidence.'
      : data.status === 'NOT VERIFIED' || data.status === 'Verification Failed' || data.status === 'Suspicious'
        ? 'Verification could not be completed successfully. See the failure reason and try again if applicable.'
        : 'Document authenticity could not be confirmed because sufficient official evidence was unavailable.'

  const failureMeta = data.metadata_analysis as Record<string, unknown>
  const hasFailureMeta = Boolean(failureMeta && failureMeta.error_code)

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-8 sm:px-6">
      {/* Header Verdict Banner */}
      <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
        <div className={`flex flex-col justify-between gap-4 p-6 text-white sm:flex-row sm:items-center ${theme.bg}`}>
          <div className="flex items-start gap-3">
            <StatusIcon className="mt-0.5 h-9 w-9 shrink-0" />
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider opacity-90">
                Verification ID: {data.verification_code}
              </p>
              <h1 className="text-2xl font-extrabold tracking-tight">{data.status}</h1>
              <p className="mt-1 text-xs opacity-95">{statusSummary}</p>
              {data.is_admin_overridden && (
                <span className="mt-1 inline-block rounded bg-white/20 px-2 py-0.5 text-[11px] font-semibold">
                  Reviewed &amp; Confirmed by Administrator
                </span>
              )}
            </div>
          </div>

          <div className="text-left sm:text-right">
            {data.status === 'VERIFIED' || data.status === 'VERIFIED OFFICIAL' ? (
              <>
                <p className="text-xs uppercase opacity-90">Verification Result</p>
                <p className="text-2xl font-extrabold">{data.confidence_score.toFixed(1)}% – Verified</p>
              </>
            ) : (
              <>
                <p className="text-xs uppercase opacity-90">Result Status</p>
                <p className="text-xl font-extrabold">{data.status}</p>
              </>
            )}
            <a
              href={getVerificationReportUrl(data.verification_code)}
              className="mt-2 inline-flex items-center gap-1.5 rounded-md bg-white px-3.5 py-1.5 text-xs font-bold text-navy-900 hover:bg-navy-50"
            >
              <Download className="h-3.5 w-3.5" />
              Download PDF Report
            </a>
          </div>
        </div>

        <div className="space-y-4 p-6">
          <div className={`rounded-lg border p-4 text-sm leading-relaxed ${theme.soft}`}>
            {data.explanation}
          </div>

          {hasFailureMeta && (
            <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-900">
              <strong>Failure Details:</strong>{' '}
              Stage: <code>{String(failureMeta.failed_stage ?? 'unknown')}</code> ·{' '}
              Code: <code>{String(failureMeta.error_code)}</code> ·{' '}
              Retryable: <strong>{failureMeta.retryable ? 'Yes' : 'No'}</strong>
            </div>
          )}

          <dl className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div>
              <dt className="text-xs uppercase text-slate-500">Filename</dt>
              <dd className="truncate text-sm font-semibold text-navy-900">{data.filename}</dd>
            </div>
            <div>
              <dt className="text-xs uppercase text-slate-500">Claimed University</dt>
              <dd className="text-sm font-semibold text-navy-900">{data.claimed_university}</dd>
            </div>
            <div>
              <dt className="text-xs uppercase text-slate-500">Identified University</dt>
              <dd className="text-sm font-semibold text-navy-900">
                {data.identified_university ?? 'Not identified'}
              </dd>
            </div>
            <div>
              <dt className="text-xs uppercase text-slate-500">Document Type</dt>
              <dd className="text-sm font-semibold text-navy-900">{data.document_type}</dd>
            </div>
          </dl>

          {!ext.ocr_available && ext.ocr_used && (
            <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
              <strong>OCR Note:</strong> {ext.ocr_notes}
            </div>
          )}
        </div>
      </div>

      {/* Matched / Mismatched / Suspicious */}
      <div className="grid gap-5 md:grid-cols-3">
        <div className="rounded-xl border border-emerald-200 bg-white p-5">
          <h2 className="text-sm font-bold text-emerald-800">
            Matched Evidence ({data.matched_items.length})
          </h2>
          <ul className="mt-3 space-y-2 text-xs text-slate-700">
            {data.matched_items.length === 0 ? (
              <li className="text-slate-400">No authoritative matches recorded.</li>
            ) : (
              data.matched_items.map((item, i) => <li key={i}>• {item}</li>)
            )}
          </ul>
        </div>

        <div className="rounded-xl border border-red-200 bg-white p-5">
          <h2 className="text-sm font-bold text-red-800">
            Mismatches ({data.mismatched_items.length})
          </h2>
          <ul className="mt-3 space-y-2 text-xs text-slate-700">
            {data.mismatched_items.length === 0 ? (
              <li className="text-slate-400">No contradictions detected.</li>
            ) : (
              data.mismatched_items.map((item, i) => <li key={i}>• {item}</li>)
            )}
          </ul>
        </div>

        <div className="rounded-xl border border-amber-200 bg-white p-5">
          <h2 className="text-sm font-bold text-amber-900">
            Suspicious Findings ({data.suspicious_findings.length})
          </h2>
          <ul className="mt-3 space-y-2 text-xs text-slate-700">
            {data.suspicious_findings.length === 0 ? (
              <li className="text-slate-400">No anomalies flagged.</li>
            ) : (
              data.suspicious_findings.map((item, i) => <li key={i}>• {item}</li>)
            )}
          </ul>
        </div>
      </div>

      {/* Detailed Evidence Table */}
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
        <div className="border-b border-slate-200 px-5 py-3.5">
          <h2 className="font-bold text-navy-900">Detailed Multi-Factor Evidence</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-navy-50 uppercase text-navy-900">
              <tr>
                <th className="px-4 py-2.5">Category</th>
                <th className="px-4 py-2.5">Check</th>
                <th className="px-4 py-2.5">Outcome</th>
                <th className="px-4 py-2.5">Impact</th>
                <th className="px-4 py-2.5">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.evidence.map((ev) => (
                <tr key={ev.id}>
                  <td className="px-4 py-2.5 font-semibold uppercase text-slate-600">{ev.category}</td>
                  <td className="px-4 py-2.5 font-semibold text-navy-900">{ev.name}</td>
                  <td className="px-4 py-2.5">
                    <span
                      className={`rounded px-2 py-0.5 font-bold uppercase ${
                        ev.outcome === 'pass'
                          ? 'bg-emerald-100 text-emerald-800'
                          : ev.outcome === 'fail'
                            ? 'bg-red-100 text-red-800'
                            : ev.outcome === 'warn'
                              ? 'bg-amber-100 text-amber-900'
                              : 'bg-slate-100 text-slate-700'
                      }`}
                    >
                      {ev.outcome}
                    </span>
                  </td>
                  <td className="px-4 py-2.5 font-mono">
                    {ev.score_delta >= 0 ? `+${ev.score_delta}` : ev.score_delta}
                  </td>
                  <td className="px-4 py-2.5 text-slate-700">{ev.details}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Extracted Info, Metadata & Digital Signature */}
      <div className="grid gap-5 md:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="font-bold text-navy-900">Extracted Academic Information</h2>
          <dl className="mt-3 grid grid-cols-2 gap-2.5 text-xs">
            <div><dt className="text-slate-500">Department</dt><dd className="font-semibold">{ext.department ?? '—'}</dd></div>
            <div><dt className="text-slate-500">Regulation</dt><dd className="font-semibold">{ext.regulation ?? '—'}</dd></div>
            <div><dt className="text-slate-500">Degree</dt><dd className="font-semibold">{ext.degree ?? '—'}</dd></div>
            <div><dt className="text-slate-500">Semester</dt><dd className="font-semibold">{ext.semester ?? '—'}</dd></div>
            <div><dt className="text-slate-500">Reference No.</dt><dd className="font-mono font-semibold">{ext.reference_number ?? '—'}</dd></div>
            <div><dt className="text-slate-500">Academic Year</dt><dd className="font-semibold">{ext.academic_year ?? '—'}</dd></div>
            <div className="col-span-2"><dt className="text-slate-500">Subject Codes</dt><dd className="font-mono font-semibold">{ext.subject_codes.length ? ext.subject_codes.join(', ') : '—'}</dd></div>
            <div className="col-span-2"><dt className="text-slate-500">Signatory</dt><dd className="font-semibold">{ext.signatory_info ?? '—'}</dd></div>
          </dl>
        </div>

        <div className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 text-xs">
          <div>
            <h2 className="text-sm font-bold text-navy-900">Metadata &amp; Digital Signature</h2>
            <p className="mt-2 text-slate-600">
              <strong>Software:</strong> {data.metadata.creator_software ?? data.metadata.producer ?? 'Not present'}
            </p>
            <p className="mt-1 text-slate-600">
              <strong>Pages / Images:</strong> {data.metadata.page_count ?? '—'} / {data.metadata.embedded_image_count}
            </p>
            <p className="mt-1 text-slate-600">
              <strong>OCR Extraction:</strong>{' '}
              {ext.ocr_used
                ? ext.ocr_available
                  ? `Tesseract OCR ran (${ext.text_char_count} chars)`
                  : 'Tesseract OCR unavailable'
                : 'Not required (embedded text extracted)'}
            </p>
            <p className="mt-1 text-slate-600">
              <strong>Digital Signature:</strong> {data.signature_result.notes || 'None'}
            </p>
            <p className="mt-1 text-slate-600">
              <strong>Static Malware Check:</strong>{' '}
              <span className="font-semibold uppercase text-emerald-700">{data.malware_scan_status}</span>
            </p>
          </div>
          <div className="rounded bg-slate-50 p-2.5">
            <p className="text-[10px] font-semibold uppercase text-slate-500">SHA-256 Hash</p>
            <p className="mt-0.5 break-all font-mono text-[10px] text-slate-700">{data.sha256_hash}</p>
          </div>
        </div>
      </div>

      {/* Official sources */}
      {data.official_source_refs.length > 0 && (
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="font-bold text-navy-900">Official University Source References</h2>
          <ul className="mt-3 space-y-2 text-sm">
            {data.official_source_refs.map((ref, idx) => (
              <li key={idx} className="flex items-center justify-between gap-2 rounded bg-navy-50 px-3 py-2">
                <span className="text-xs font-medium text-navy-900">{ref.title}</span>
                <a
                  href={ref.url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex shrink-0 items-center gap-1 text-xs font-semibold text-navy-700 hover:underline"
                >
                  Open <ExternalLink className="h-3 w-3" />
                </a>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Report Incorrect Result */}
      <form onSubmit={(e) => void submitDispute(e)} className="rounded-xl border border-slate-200 bg-white p-5">
        <h2 className="flex items-center gap-2 text-sm font-bold text-navy-900">
          <Flag className="h-4 w-4 text-navy-700" />
          Report Incorrect Result / Request Manual Review
        </h2>
        <div className="mt-3 flex flex-col gap-2 sm:flex-row">
          <input
            type="text"
            value={comment}
            onChange={(e) => setComment(e.target.value)}
            placeholder="Explain why you believe this result should be manually reviewed..."
            className="flex-1 rounded-md border border-slate-300 px-3 py-2 text-xs"
          />
          <button
            type="submit"
            disabled={comment.trim().length < 5}
            className="rounded-md bg-navy-900 px-4 py-2 text-xs font-semibold text-white hover:bg-navy-800 disabled:opacity-50"
          >
            Submit Review Request
          </button>
        </div>
        {reportMsg && <p className="mt-2 text-xs font-medium text-emerald-700">{reportMsg}</p>}
      </form>

      <p className="text-center text-xs text-slate-500">
        Disclaimer: This result is an automated evidence-based assessment generated by Campus Seal, not an official university certificate.
      </p>
    </div>
  )
}
