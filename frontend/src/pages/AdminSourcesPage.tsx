import { type FormEvent, useEffect, useState } from 'react'
import { ExternalLink, Globe, Plus, RefreshCw, Trash2 } from 'lucide-react'
import { getApiErrorMessage } from '../services/api'
import {
  checkOfficialSourceLive,
  createOfficialSource,
  createReference,
  deleteOfficialSource,
  deleteReference,
  fetchOfficialSources,
  fetchReferences,
  fetchUniversities,
  type OfficialSource,
  type University,
  type UniversityReference,
} from '../services/platformApi'

export function AdminSourcesPage() {
  const [universities, setUniversities] = useState<University[]>([])
  const [sources, setSources] = useState<OfficialSource[]>([])
  const [refs, setRefs] = useState<UniversityReference[]>([])
  const [checkingId, setCheckingId] = useState<number | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  // Add source form
  const [url, setUrl] = useState('')
  const [title, setTitle] = useState('')
  const [category, setCategory] = useState('official_portal')

  // Add reference form
  const [refType, setRefType] = useState('subject_code')
  const [refCode, setRefCode] = useState('')
  const [refTitle, setRefTitle] = useState('')
  const [refReg, setRefReg] = useState('2021')

  async function load() {
    const [u, s, r] = await Promise.all([
      fetchUniversities(),
      fetchOfficialSources(),
      fetchReferences(),
    ])
    setUniversities(u)
    setSources(s)
    setRefs(r)
  }

  useEffect(() => {
    void load()
  }, [])

  async function handleCheck(id: number) {
    setCheckingId(id)
    setNotice(null)
    try {
      const res = await checkOfficialSourceLive(id)
      setNotice(`Checked ${res.url} → ${res.availability_status} (HTTP ${res.http_status ?? 'N/A'})`)
      await load()
    } catch (err) {
      setNotice(getApiErrorMessage(err, 'Check failed.'))
    } finally {
      setCheckingId(null)
    }
  }

  async function handleAddSource(e: FormEvent) {
    e.preventDefault()
    if (!universities[0]) return
    try {
      await createOfficialSource({
        university_id: universities[0].id,
        url,
        page_title: title,
        source_category: category,
        extracted_summary: '',
        extracted_keywords: [],
      })
      setUrl('')
      setTitle('')
      await load()
      setNotice('Official source added.')
    } catch (err) {
      setNotice(getApiErrorMessage(err, 'Failed to add source.'))
    }
  }

  async function handleAddRef(e: FormEvent) {
    e.preventDefault()
    if (!universities[0]) return
    try {
      await createReference({
        university_id: universities[0].id,
        ref_type: refType,
        code: refCode,
        title: refTitle,
        regulation: refReg || null,
      })
      setRefCode('')
      setRefTitle('')
      await load()
      setNotice('Reference record added.')
    } catch (err) {
      setNotice(getApiErrorMessage(err, 'Failed to add reference.'))
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold text-navy-900">
          <Globe className="h-6 w-6 text-navy-700" />
          Official University Sources &amp; Reference Registry
        </h1>
        <p className="text-sm text-slate-600">
          Verified public Anna University portals (SSRF-protected &amp; robots.txt-compliant) and curated academic reference codes.
        </p>
      </div>

      {notice && (
        <div className="rounded-lg border border-navy-200 bg-navy-50 px-4 py-2.5 text-sm text-navy-900">
          {notice}
        </div>
      )}

      {/* Sources table */}
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-navy-50 uppercase text-navy-900">
              <tr>
                <th className="px-4 py-3">Portal</th>
                <th className="px-4 py-3">Category</th>
                <th className="px-4 py-3">Availability</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {sources.map((s) => (
                <tr key={s.id}>
                  <td className="px-4 py-3">
                    <p className="font-semibold text-navy-900">{s.page_title || s.domain}</p>
                    <a
                      href={s.url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 font-mono text-[11px] text-navy-700 hover:underline"
                    >
                      {s.url} <ExternalLink className="h-3 w-3" />
                    </a>
                  </td>
                  <td className="px-4 py-3">{s.source_category}</td>
                  <td className="px-4 py-3">
                    <span
                      className={`rounded px-2 py-0.5 font-semibold uppercase ${
                        s.availability_status === 'reachable'
                          ? 'bg-emerald-100 text-emerald-800'
                          : s.availability_status === 'unchecked'
                            ? 'bg-slate-100 text-slate-600'
                            : 'bg-amber-100 text-amber-900'
                      }`}
                    >
                      {s.availability_status}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-right">
                    <div className="inline-flex gap-1.5">
                      <button
                        type="button"
                        disabled={checkingId === s.id}
                        onClick={() => void handleCheck(s.id)}
                        className="inline-flex items-center gap-1 rounded bg-navy-900 px-2.5 py-1 text-white hover:bg-navy-800 disabled:opacity-60"
                      >
                        <RefreshCw className={`h-3 w-3 ${checkingId === s.id ? 'animate-spin' : ''}`} />
                        Check
                      </button>
                      <button
                        type="button"
                        onClick={() => void deleteOfficialSource(s.id).then(load)}
                        className="rounded border border-red-200 p-1 text-red-700 hover:bg-red-50"
                        aria-label="Delete source"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="grid gap-5 md:grid-cols-2">
        <form onSubmit={(e) => void handleAddSource(e)} className="space-y-3 rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="flex items-center gap-1.5 font-bold text-navy-900">
            <Plus className="h-4 w-4" /> Add Official Source
          </h2>
          <input required type="url" value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://..." className="w-full rounded border border-slate-300 px-3 py-2 text-xs" />
          <input required value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Page title" className="w-full rounded border border-slate-300 px-3 py-2 text-xs" />
          <input value={category} onChange={(e) => setCategory(e.target.value)} placeholder="Category" className="w-full rounded border border-slate-300 px-3 py-2 text-xs" />
          <button type="submit" className="rounded bg-navy-900 px-4 py-2 text-xs font-semibold text-white">Add Source</button>
        </form>

        <form onSubmit={(e) => void handleAddRef(e)} className="space-y-3 rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="flex items-center gap-1.5 font-bold text-navy-900">
            <Plus className="h-4 w-4" /> Add Subject Code / Regulation Reference
          </h2>
          <div className="grid grid-cols-2 gap-2">
            <select value={refType} onChange={(e) => setRefType(e.target.value)} className="rounded border border-slate-300 px-2 py-2 text-xs">
              <option value="subject_code">Subject Code</option>
              <option value="regulation">Regulation</option>
              <option value="department">Department</option>
              <option value="degree">Degree</option>
            </select>
            <input value={refReg} onChange={(e) => setRefReg(e.target.value)} placeholder="Regulation (e.g. 2021)" className="rounded border border-slate-300 px-2 py-2 text-xs" />
          </div>
          <input required value={refCode} onChange={(e) => setRefCode(e.target.value)} placeholder="Code (e.g. CS3591)" className="w-full rounded border border-slate-300 px-3 py-2 font-mono text-xs uppercase" />
          <input required value={refTitle} onChange={(e) => setRefTitle(e.target.value)} placeholder="Official title" className="w-full rounded border border-slate-300 px-3 py-2 text-xs" />
          <button type="submit" className="rounded bg-navy-900 px-4 py-2 text-xs font-semibold text-white">Save Reference</button>
        </form>
      </div>

      {/* Reference list */}
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
        <div className="border-b border-slate-200 px-5 py-3">
          <h2 className="font-bold text-navy-900">Verified Reference Records ({refs.length})</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-navy-50 uppercase text-navy-900">
              <tr>
                <th className="px-4 py-2">Type</th>
                <th className="px-4 py-2">Code</th>
                <th className="px-4 py-2">Title</th>
                <th className="px-4 py-2">Reg</th>
                <th className="px-4 py-2 text-right">Remove</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {refs.map((r) => (
                <tr key={r.id}>
                  <td className="px-4 py-2 uppercase text-slate-500">{r.ref_type}</td>
                  <td className="px-4 py-2 font-mono font-bold text-navy-900">{r.code}</td>
                  <td className="px-4 py-2">{r.title}</td>
                  <td className="px-4 py-2">{r.regulation ?? '—'}</td>
                  <td className="px-4 py-2 text-right">
                    <button
                      type="button"
                      onClick={() => void deleteReference(r.id).then(load)}
                      className="text-red-700 hover:underline"
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
