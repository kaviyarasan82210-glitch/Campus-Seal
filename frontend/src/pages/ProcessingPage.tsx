import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { CheckCircle2, Loader2, ShieldAlert } from 'lucide-react'
import { fetchJobStatus, type VerificationJobStatus } from '../services/platformApi'

const steps = [
  'Uploading & running static security scan',
  'Extracting text, metadata & running OCR if needed',
  'Running OCR / visual cues if needed',
  'Comparing against official university sources & signatures',
  'Generating evidence-based classification',
]

export function ProcessingPage() {
  const { jobId } = useParams()
  const navigate = useNavigate()
  const [job, setJob] = useState<VerificationJobStatus | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!jobId) return
    let active = true
    let timer: number | undefined

    async function poll() {
      try {
        const data = await fetchJobStatus(jobId!)
        if (!active) return
        setJob(data)
        if (data.status === 'completed' && data.verification_code) {
          timer = window.setTimeout(() => {
            navigate(`/results/${data.verification_code}`, { replace: true })
          }, 600)
        } else if (data.status === 'queued' || data.status === 'processing') {
          timer = window.setTimeout(() => void poll(), 900)
        }
      } catch {
        if (active) setError('Could not load verification job status.')
      }
    }

    void poll()
    return () => {
      active = false
      if (timer) window.clearTimeout(timer)
    }
  }, [jobId, navigate])

  const pct = job?.progress_percent ?? 10

  return (
    <div className="mx-auto max-w-2xl px-4 py-14 sm:px-6">
      <div className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
        <div className="flex items-center gap-3">
          {job?.status === 'failed' || error ? (
            <ShieldAlert className="h-8 w-8 text-red-600" />
          ) : job?.status === 'completed' ? (
            <CheckCircle2 className="h-8 w-8 text-emerald-600" />
          ) : (
            <Loader2 className="h-8 w-8 animate-spin text-navy-700" />
          )}
          <div>
            <h1 className="text-xl font-bold text-navy-900">
              {job?.status === 'failed'
                ? 'Verification Failed'
                : job?.status === 'completed'
                  ? 'Verification Complete'
                  : 'Analyzing Document Authenticity'}
            </h1>
            <p className="font-mono text-xs text-slate-500">
              Job {jobId} {job?.filename ? `· ${job.filename}` : ''}
            </p>
          </div>
        </div>

        <div className="mt-6">
          <div className="flex justify-between text-xs font-semibold text-navy-900">
            <span>{job?.current_step ?? 'Initializing...'}</span>
            <span>{pct}%</span>
          </div>
          <div className="mt-2 h-3 overflow-hidden rounded-full bg-navy-100">
            <div
              className={`h-full transition-all duration-300 ${
                job?.status === 'failed' ? 'bg-red-600' : 'bg-navy-900'
              }`}
              style={{ width: `${pct}%` }}
            />
          </div>
        </div>

        <ul className="mt-6 space-y-2.5 text-sm text-slate-600">
          {steps.map((label, idx) => {
            const threshold = (idx + 1) * 20
            const done = pct >= threshold
            return (
              <li key={label} className="flex items-center gap-2.5">
                <CheckCircle2
                  className={`h-4 w-4 shrink-0 ${done ? 'text-emerald-600' : 'text-slate-300'}`}
                />
                <span className={done ? 'font-medium text-navy-900' : ''}>{label}</span>
              </li>
            )
          })}
        </ul>

        {(job?.error_message || error) && (
          <div className="mt-6 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-900">
            <p className="font-semibold">Error details:</p>
            <p className="mt-1 text-xs">{job?.error_message || error}</p>
            <Link
              to="/upload"
              className="mt-3 inline-block rounded bg-navy-900 px-3 py-1.5 text-xs font-semibold text-white"
            >
              Try Another Document
            </Link>
          </div>
        )}
      </div>
    </div>
  )
}
