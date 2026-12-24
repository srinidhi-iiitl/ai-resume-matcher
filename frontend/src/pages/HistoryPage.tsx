import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Download, Eye, History, Trash2 } from 'lucide-react'
import { api } from '../lib/api'
import { useAnalysis } from '../context/AnalysisContext'
import { AnalysisHistoryItem } from '../lib/types'
import { EmptyState, LoadingSkeleton } from '../components/EmptyState'
import { SkillBadge } from '../components/SkillBadge'

export function HistoryPage() {
  const [items, setItems] = useState<AnalysisHistoryItem[]>([])
  const [loading, setLoading] = useState(true)
  const { setCurrentAnalysis, setLastJdText } = useAnalysis()
  const navigate = useNavigate()

  const load = () => {
    setLoading(true)
    api.listAnalyses()
      .then((res) => setItems(res.analyses || []))
      .catch(() => {})
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    load()
  }, [])

  const openItem = async (id: string) => {
    const data = await api.getAnalysis(id)
    setCurrentAnalysis(data)
    if (data.jd_text) setLastJdText(data.jd_text)
    navigate('/analyze')
  }

  const removeItem = async (id: string) => {
    await api.deleteAnalysis(id)
    setItems((prev) => prev.filter((x) => x.id !== id))
  }

  if (loading) return <LoadingSkeleton rows={4} />

  if (!items.length) {
    return (
      <EmptyState
        icon={<History className="w-6 h-6" />}
        title="No analysis history yet"
        description="Your completed resume analyses appear here so you can reopen reports, download PDFs, or delete stored records anytime."
        actionLabel="Run First Analysis"
        actionTo="/analyze"
      />
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Analysis History</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
          Inspect past analyses, export PDF reports, or permanently delete records.
        </p>
      </div>

      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="text-[11px] uppercase text-slate-500 bg-slate-50 dark:bg-slate-800/60 border-b border-slate-200 dark:border-slate-800">
              <tr>
                <th className="py-3 px-4">Role / Company</th>
                <th className="py-3 px-4">Score</th>
                <th className="py-3 px-4">Quality</th>
                <th className="py-3 px-4">Skills</th>
                <th className="py-3 px-4">Engine</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
              {items.map((item) => (
                <tr key={item.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/30">
                  <td className="py-3 px-4">
                    <div className="font-semibold text-xs sm:text-sm">{item.job_title}</div>
                    <div className="text-[11px] text-slate-500">
                      {item.company || '—'} · {item.created_at ? new Date(item.created_at).toLocaleDateString() : ''}
                    </div>
                  </td>
                  <td className="py-3 px-4">
                    <span className="font-bold text-brand-600 tabular-nums">{item.overall_score}%</span>
                  </td>
                  <td className="py-3 px-4 text-xs tabular-nums">{item.quality_score ?? '—'}/100</td>
                  <td className="py-3 px-4">
                    <SkillBadge label={`${item.matched_skill_count} matched`} variant="matched" />
                  </td>
                  <td className="py-3 px-4 text-xs text-slate-500">{item.embedding_backend}</td>
                  <td className="py-3 px-4">
                    <div className="flex items-center justify-end gap-1.5">
                      <button onClick={() => openItem(item.id)} className="btn-secondary py-1 px-2 text-xs" title="Open">
                        <Eye className="w-3.5 h-3.5" />
                      </button>
                      <button onClick={() => api.downloadPdfReport(item.id)} className="btn-secondary py-1 px-2 text-xs" title="Download PDF">
                        <Download className="w-3.5 h-3.5" />
                      </button>
                      <button onClick={() => removeItem(item.id)} className="p-1.5 rounded-lg text-slate-400 hover:text-rose-600" title="Delete">
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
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
