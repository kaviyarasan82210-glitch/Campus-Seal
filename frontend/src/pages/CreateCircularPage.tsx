import { type FormEvent, useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { FilePlus2, Upload } from 'lucide-react'
import {
  createCircular,
  fetchDepartments,
  getApiErrorMessage,
} from '../services/api'
import type { Department } from '../types'

export function CreateCircularPage() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const parentId = searchParams.get('parent')

  const [departments, setDepartments] = useState<Department[]>([])
  const [title, setTitle] = useState('')
  const [departmentId, setDepartmentId] = useState<string>('')
  const [category, setCategory] = useState('Examinations')
  const [description, setDescription] = useState('')
  const [issueDate, setIssueDate] = useState(() => new Date().toISOString().slice(0, 10))
  const [expiryDate, setExpiryDate] = useState('')
  const [submitNow, setSubmitNow] = useState(true)
  const [file, setFile] = useState<File | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    void fetchDepartments().then((list) => {
      setDepartments(list)
      if (list.length > 0) setDepartmentId(String(list[0].id))
    })
  }, [])

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!file) {
      setError('Please select a valid PDF circular file.')
      return
    }
    setSubmitting(true)
    setError(null)
    try {
      const formData = new FormData()
      formData.append('title', title)
      formData.append('department_id', departmentId)
      formData.append('category', category)
      formData.append('description', description)
      formData.append('issue_date', issueDate)
      if (expiryDate) formData.append('expiry_date', expiryDate)
      formData.append('submit_for_approval', String(submitNow))
      if (parentId) formData.append('parent_circular_id', parentId)
      formData.append('file', file)

      await createCircular(formData)
      navigate('/approvals')
    } catch (err) {
      setError(getApiErrorMessage(err, 'Failed to create circular.'))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold text-navy-900">
          <FilePlus2 className="h-6 w-6 text-navy-700" />
          {parentId ? 'Publish Corrected Circular Version' : 'Create Academic Circular'}
        </h1>
        <p className="text-sm text-slate-600">
          Upload a validated PDF circular. After administrator approval, it can be digitally signed with RSA-PSS and published.
        </p>
      </div>

      <form
        onSubmit={(e) => void handleSubmit(e)}
        className="space-y-4 rounded-xl border border-slate-200 bg-white p-6 shadow-xs"
      >
        <div>
          <label className="block text-sm font-medium text-slate-700">Circular Title</label>
          <input
            required
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="e.g. Revised Semester Fee Payment Circular"
            className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
          />
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="block text-sm font-medium text-slate-700">Department</label>
            <select
              required
              value={departmentId}
              onChange={(e) => setDepartmentId(e.target.value)}
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
            >
              {departments.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700">Category</label>
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="Examinations">Examinations</option>
              <option value="Fees">Fees</option>
              <option value="Events">Events</option>
              <option value="Academics">Academics</option>
              <option value="Administration">Administration</option>
            </select>
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="block text-sm font-medium text-slate-700">Issue Date</label>
            <input
              type="date"
              required
              value={issueDate}
              onChange={(e) => setIssueDate(e.target.value)}
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700">
              Expiry Date (optional)
            </label>
            <input
              type="date"
              value={expiryDate}
              onChange={(e) => setExpiryDate(e.target.value)}
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700">Description</label>
          <textarea
            rows={3}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Brief summary for students..."
            className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
          />
        </div>

        <div>
          <label className="flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed border-slate-300 bg-navy-50 px-4 py-6 text-center hover:border-navy-700">
            <Upload className="h-6 w-6 text-navy-700" />
            <span className="mt-1 text-sm font-semibold text-navy-900">
              {file ? file.name : 'Choose PDF Circular File'}
            </span>
            <span className="text-xs text-slate-500">PDF only · Max 10 MB</span>
            <input
              type="file"
              accept=".pdf,application/pdf"
              className="hidden"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            />
          </label>
        </div>

        <label className="flex items-center gap-2 text-sm text-slate-700">
          <input
            type="checkbox"
            checked={submitNow}
            onChange={(e) => setSubmitNow(e.target.checked)}
          />
          Submit immediately for Administrator approval
        </label>

        {error && (
          <p className="rounded-md border border-red-200 bg-red-50 p-3 text-xs text-red-800">
            {error}
          </p>
        )}

        <button
          type="submit"
          disabled={submitting}
          className="w-full rounded-md bg-navy-900 px-4 py-2.5 text-sm font-semibold text-white hover:bg-navy-800 disabled:opacity-60"
        >
          {submitting ? 'Uploading & Validating PDF...' : 'Upload Circular'}
        </button>
      </form>
    </div>
  )
}
