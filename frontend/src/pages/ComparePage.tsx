import React, { useEffect, useState } from 'react'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { GitCompare, Loader2 } from 'lucide-react'
import { api } from '../lib/api'
import { useAnalysis } from '../context/AnalysisContext'
import { ResumeListItem } from '../lib/types'
import { EmptyState } from '../components/EmptyState'
import { SkillBadge } from '../components/SkillBadge'

export function ComparePage() {
  const { lastJdText } = useAnalysis()
  const [resumes, setResumes] = useState<ResumeListItem[]>([])
  const [idA, setIdA] = useState('')
  const [idB, setIdB] = useState('')
  const [jdText, setJdText] = useState(lastJdText || '')
  const [result, setResult] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api.listResumes().then((res) => {
      const list = res.resumes || []
      setResumes(list)
      if (list.length >= 2) {
        const newest = list[0]
        const distinct = list.find((r: ResumeListItem) => r.id !== newest.id && r.label !== newest.label) || list[1]
        setIdA(distinct.id)
        setIdB(newest.id)
      } else if (list.length === 1) {
        setIdA(list[0].id)
      }
    }).catch(() => {})
  }, [])

  const handleCompare = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!idA || !idB || jdText.trim().length < 20) {
      setError('Select two resume versions and provide a job description (20+ chars).')
      return
    }
    setError(null)
    setLoading(true)
    try {
      const res = await api.compareResumes({ resume_id_a: idA, resume_id_b: idB, job_description: jdText })
      setResult(res)
    } catch (err: any) {
      setError(err.message || 'Comparison failed.')
    } finally {
      setLoading(false)
    }
  }

  if (resumes.length < 2) {
    return (
      <EmptyState
        icon={<GitCompare className="w-6 h-6" />}
        title="Upload at least two resume versions"
        description="Analyze or upload two versions of your resume to compare scores, dimension deltas, and skill coverage side by side."
        actionLabel="Analyze a Resume"
        actionTo="/analyze"
      />
    )
  }

  const chartData = result?.dimension_deltas?.map((d: any) => ({
    dimension: d.label.replace(' Similarity', '').replace(' Matching', '').replace(' Relevance', ''),
    A: d.score_a ?? 0,
    B: d.score_b ?? 0,
  })) || []

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Compare Resume Versions</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
          Measure concrete improvements across resume iterations against the same target job description.
        </p>
      </div>

      <form onSubmit={handleCompare} className="card p-5 space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="label-text" htmlFor="res-a">Baseline Version (A)</label>
            <select id="res-a" value={idA} onChange={(e) => setIdA(e.target.value)} className="input-field">
              {resumes.map((r) => (
                <option key={r.id} value={r.id}>
                  v{r.version_number} — {r.label} ({r.skill_count} skills) · #{r.id.slice(0, 4)}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="label-text" htmlFor="res-b">Updated Version (B)</label>
            <select id="res-b" value={idB} onChange={(e) => setIdB(e.target.value)} className="input-field">
              {resumes.map((r) => (
                <option key={r.id} value={r.id}>
                  v{r.version_number} — {r.label} ({r.skill_count} skills) · #{r.id.slice(0, 4)}
                </option>
              ))}
            </select>
          </div>
        </div>
        <div>
          <label className="label-text" htmlFor="cmp-jd">Target Job Description</label>
          <textarea
            id="cmp-jd"
            value={jdText}
            onChange={(e) => setJdText(e.target.value)}
            rows={4}
            placeholder="Paste the job description to benchmark both versions fairly..."
            className="input-field text-xs"
          />
        </div>
        {error && <p className="text-xs text-rose-600">{error}</p>}
        <button type="submit" disabled={loading} className="btn-primary">
          {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <GitCompare className="w-4 h-4" />}
          Compare Versions
        </button>
      </form>

      {result && (
        <div className="space-y-5">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="card p-4">
              <div className="text-xs text-slate-500">Version A Overall</div>
              <div className="text-2xl font-bold mt-1">{result.resume_a.overall_score}%</div>
              <div className="text-xs text-slate-400">{result.resume_a.label}</div>
            </div>
            <div className="card p-4">
              <div className="text-xs text-slate-500">Version B Overall</div>
              <div className="text-2xl font-bold text-brand-600 mt-1">{result.resume_b.overall_score}%</div>
              <div className="text-xs text-slate-400">{result.resume_b.label}</div>
            </div>
            <div className="card p-4">
              <div className="text-xs text-slate-500">Net Delta (B − A)</div>
              <div
                className={`text-2xl font-bold mt-1 ${
                  result.overall_delta >= 0 ? 'text-emerald-600' : 'text-rose-600'
                }`}
              >
                {result.overall_delta >= 0 ? '+' : ''}
                {result.overall_delta} pts
              </div>
              <div className="text-xs text-slate-400">Quality delta: {result.quality_delta >= 0 ? '+' : ''}{result.quality_delta}</div>
            </div>
          </div>

          <div className="card p-5">
            <h3 className="text-sm font-semibold mb-4">Dimension-by-Dimension Comparison</h3>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                  <XAxis dataKey="dimension" tick={{ fontSize: 11, fill: '#64748b' }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: '#64748b' }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="A" name={result.resume_a.label} fill="#94a3b8" radius={[4, 4, 0, 0]} isAnimationActive={false} />
                  <Bar dataKey="B" name={result.resume_b.label} fill="#2563eb" radius={[4, 4, 0, 0]} isAnimationActive={false} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="card p-5 grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <h4 className="text-xs font-semibold text-emerald-600 uppercase mb-2">Skills Gained in B</h4>
              <div className="flex flex-wrap gap-1.5">
                {result.skills_added.map((s: string) => (
                  <SkillBadge key={s} label={`+ ${s}`} variant="matched" />
                ))}
                {!result.skills_added.length && <span className="text-xs text-slate-500">None</span>}
              </div>
            </div>
            <div>
              <h4 className="text-xs font-semibold text-rose-600 uppercase mb-2">Skills Removed in B</h4>
              <div className="flex flex-wrap gap-1.5">
                {result.skills_removed.map((s: string) => (
                  <SkillBadge key={s} label={`− ${s}`} variant="missing_req" />
                ))}
                {!result.skills_removed.length && <span className="text-xs text-slate-500">None</span>}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
