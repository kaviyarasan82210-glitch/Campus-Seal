import { type FormEvent, useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { FileCheck2, ShieldAlert, Upload } from 'lucide-react'
import { getApiErrorMessage } from '../services/api'
import {
  fetchSupportedFormats,
  fetchUniversities,
  submitDocumentForVerification,
  type University,
} from '../services/platformApi'

export function UploadDocumentPage() {
  const navigate = useNavigate()
  const [universities, setUniversities] = useState<University[]>([])
  const [universityId, setUniversityId] = useState<string>('')
  const [formats, setFormats] = useState<string[]>([])
  const [maxMb, setMaxMb] = useState<number>(10)
  const [file, setFile] = useState<File | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    void fetchUniversities().then((list) => {
      setUniversities(list)
      if (list.length > 0) setUniversityId(String(list[0].id))
    })
    void fetchSupportedFormats().then((info) => {
      setFormats(info.extensions)
      setMaxMb(info.max_size_mb)
    })
  }, [])

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!file) {
      setError('Please select a document to verify.')
      return
    }
    setSubmitting(true)
    setError(null)
    try {
      const job = await submitDocumentForVerification(
        file,
        universityId ? Number(universityId) : null,
      )
      navigate(`/jobs/${job.job_code}`)
    } catch (err) {
      setError(getApiErrorMessage(err, 'Failed to upload document for verification.'))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6 px-4 py-8 sm:px-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-navy-900">
          Verify Document
        </h1>
        <p className="mt-1 text-sm leading-relaxed text-slate-600">
          Upload your academic PDF document to analyse its integrity, extract document information and check available official university evidence.
        </p>
      </div>

      <form
        onSubmit={(e) => void handleSubmit(e)}
        className="space-y-5 rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
      >
        <div>
          <label htmlFor="university" className="block text-sm font-semibold text-navy-900">
            Claimed University
          </label>
          <select
            id="university"
            value={universityId}
            onChange={(e) => setUniversityId(e.target.value)}
            className="mt-1.5 w-full rounded-md border border-slate-300 px-3 py-2.5 text-sm focus:border-navy-700 focus:outline-none focus:ring-2 focus:ring-navy-700/20"
          >
            {universities.map((u) => (
              <option key={u.id} value={u.id}>
                {u.name} — {u.state}, {u.country} ({u.official_domain})
              </option>
            ))}
          </select>
        </div>

        <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-navy-50 px-6 py-12 text-center transition-colors hover:border-navy-700">
          <Upload className="h-9 w-9 text-navy-700" />
          <span className="mt-3 text-sm font-bold text-navy-900">
            {file ? file.name : 'Click to choose a document to verify'}
          </span>
          <span className="mt-1 text-xs text-slate-600">
            {file
              ? `${(file.size / 1024).toFixed(1)} KB ready for analysis`
              : `Max ${maxMb} MB · Scripts and macros are never executed`}
          </span>
          <input
            type="file"
            className="hidden"
            accept={formats.join(',')}
            onChange={(e) => {
              setFile(e.target.files?.[0] ?? null)
              setError(null)
            }}
          />
        </label>

        {formats.length > 0 && (
          <div className="rounded-lg bg-slate-50 p-3">
            <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
              Supported Formats
            </p>
            <div className="mt-1.5 flex flex-wrap gap-1.5">
              {formats.map((ext) => (
                <span
                  key={ext}
                  className="rounded bg-white px-2 py-0.5 font-mono text-[11px] text-navy-800 ring-1 ring-slate-200"
                >
                  {ext.toUpperCase()}
                </span>
              ))}
            </div>
          </div>
        )}

        {error && (
          <div className="flex items-start gap-2 rounded-md border border-red-200 bg-red-50 p-3 text-xs text-red-800">
            <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" />
            <p>{error}</p>
          </div>
        )}

        <button
          type="submit"
          disabled={!file || submitting}
          className="inline-flex min-h-[48px] w-full items-center justify-center gap-2 rounded-md bg-navy-900 px-4 py-3 text-sm font-bold text-white hover:bg-navy-800 disabled:opacity-60"
        >
          <FileCheck2 className="h-4 w-4" />
          {submitting ? 'Uploading & Starting Verification...' : 'Start Verification'}
        </button>
      </form>
    </div>
  )
}
