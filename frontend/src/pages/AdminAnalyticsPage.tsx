import { useEffect, useState } from 'react'
import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  Tooltip,
} from 'chart.js'
import { Bar, Doughnut } from 'react-chartjs-2'
import { BarChart3 } from 'lucide-react'
import { fetchPlatformAnalytics, type PlatformAnalytics } from '../services/platformApi'

ChartJS.register(CategoryScale, LinearScale, BarElement, ArcElement, Tooltip, Legend)

export function AdminAnalyticsPage() {
  const [data, setData] = useState<PlatformAnalytics | null>(null)

  useEffect(() => {
    void fetchPlatformAnalytics().then(setData)
  }, [])

  const verdictLabels = Object.keys(data?.verdict_counts ?? {})
  const verdictValues = Object.values(data?.verdict_counts ?? {})
  const fmtLabels = Object.keys(data?.format_counts ?? {})
  const fmtValues = Object.values(data?.format_counts ?? {})

  return (
    <div className="space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold text-navy-900">
          <BarChart3 className="h-6 w-6 text-navy-700" />
          Verification Analytics
        </h1>
        <p className="text-sm text-slate-600">
          Live breakdown of classifications, uploaded document formats, and average confidence scores.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs uppercase text-slate-500">Total Verifications</p>
          <p className="mt-1 text-3xl font-bold text-navy-900">{data?.total_verifications ?? '—'}</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs uppercase text-slate-500">Documents Analyzed</p>
          <p className="mt-1 text-3xl font-bold text-navy-900">{data?.total_documents ?? '—'}</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs uppercase text-slate-500">Avg Confidence</p>
          <p className="mt-1 text-3xl font-bold text-emerald-700">{data?.average_confidence ?? 0}%</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs uppercase text-slate-500">Open Reviews</p>
          <p className="mt-1 text-3xl font-bold text-amber-700">{data?.open_reviews ?? 0}</p>
        </div>
      </div>

      <div className="grid gap-5 md:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="font-bold text-navy-900">Classification Breakdown</h2>
          <div className="mt-4 h-64">
            <Bar
              data={{
                labels: verdictLabels,
                datasets: [
                  {
                    label: 'Documents',
                    data: verdictValues,
                    backgroundColor: ['#059669', '#dc2626', '#d97706'],
                    borderRadius: 6,
                  },
                ],
              }}
              options={{
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
              }}
            />
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="font-bold text-navy-900">Uploaded Formats</h2>
          <div className="mt-4 flex h-64 items-center justify-center">
            {fmtLabels.length === 0 ? (
              <p className="text-sm text-slate-400">No documents uploaded yet.</p>
            ) : (
              <Doughnut
                data={{
                  labels: fmtLabels.map((f) => f.toUpperCase()),
                  datasets: [
                    {
                      data: fmtValues,
                      backgroundColor: ['#0f294a', '#1d4e89', '#059669', '#d97706', '#64748b', '#dc2626'],
                    },
                  ],
                }}
                options={{ responsive: true, maintainAspectRatio: false }}
              />
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
