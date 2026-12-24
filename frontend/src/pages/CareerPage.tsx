import React, { useState } from 'react'
import { Compass, Loader2, Plus, Trash2, Trophy } from 'lucide-react'
import { api } from '../lib/api'
import { useAnalysis } from '../context/AnalysisContext'
import { CareerRecommendation } from '../lib/types'
import { EmptyState } from '../components/EmptyState'
import { SkillBadge } from '../components/SkillBadge'

export function CareerPage() {
  const { currentAnalysis } = useAnalysis()
  const [tab, setTab] = useState<'roles' | 'multi-jd'>('roles')
  const [interests, setInterests] = useState('')
  const [recs, setRecs] = useState<CareerRecommendation[]>([])
  const [backend, setBackend] = useState('')
  const [disclaimer, setDisclaimer] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const [jds, setJds] = useState<Array<{ title: string; company: string; text: string }>>([
    { title: 'Backend Engineer', company: '', text: '' },
    { title: 'AI / ML Engineer', company: '', text: '' },
  ])
  const [rankings, setRankings] = useState<any[]>([])
  const [rankBackend, setRankBackend] = useState('')

  if (!currentAnalysis) {
    return (
      <EmptyState
        icon={<Compass className="w-6 h-6" />}
        title="Analyze a resume to explore career fits"
        description="Get compatibility scores across 10 engineering/data roles, personalized roadmaps, or rank multiple job descriptions at once."
        actionLabel="Analyze a Resume"
        actionTo="/analyze"
      />
    )
  }

  const runRoles = async () => {
    setError(null)
    setLoading(true)
    try {
      const payload: Record<string, any> = {
        interests: interests
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean),
      }
      if (currentAnalysis.resume_id) payload.resume_id = currentAnalysis.resume_id
      const res = await api.careerRecommendations(payload)
      setRecs(res.recommendations || [])
      setBackend(res.ranking_backend || '')
      setDisclaimer(res.disclaimer || '')
    } catch (err: any) {
      setError(err.message || 'Could not compute recommendations.')
    } finally {
      setLoading(false)
    }
  }

  const runMultiJd = async () => {
    const valid = jds.filter((j) => j.text.trim().length >= 20)
    if (!valid.length) {
      setError('Enter at least one job description with 20+ characters.')
      return
    }
    setError(null)
    setLoading(true)
    try {
      const res = await api.multiJdRank({
        resume_id: currentAnalysis.resume_id,
        job_descriptions: valid,
      })
      setRankings(res.rankings || [])
      setRankBackend(res.ranking_backend || '')
    } catch (err: any) {
      setError(err.message || 'Multi-JD ranking failed.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Career & Multi-JD Ranker</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Discover compatible engineering roles with roadmaps, or rank multiple job descriptions against your resume.
          </p>
        </div>

        <div className="inline-flex rounded-lg border border-slate-200 dark:border-slate-700 p-0.5 text-xs bg-white dark:bg-slate-900">
          <button
            onClick={() => setTab('roles')}
            className={`px-3.5 py-1.5 rounded-md font-medium ${tab === 'roles' ? 'bg-brand-600 text-white' : 'text-slate-600 dark:text-slate-400'}`}
          >
            Role Recommendations
          </button>
          <button
            onClick={() => setTab('multi-jd')}
            className={`px-3.5 py-1.5 rounded-md font-medium ${tab === 'multi-jd' ? 'bg-brand-600 text-white' : 'text-slate-600 dark:text-slate-400'}`}
          >
            Multi-JD Ranker
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 dark:bg-rose-950/30 p-3 text-xs text-rose-700 dark:text-rose-300">
          {error}
        </div>
      )}

      {tab === 'roles' ? (
        <div className="space-y-5">
          <div className="card p-5 flex flex-wrap gap-3 items-end">
            <div className="flex-1 min-w-[240px]">
              <label className="label-text" htmlFor="interests">Optional Interests (comma-separated)</label>
              <input
                id="interests"
                value={interests}
                onChange={(e) => setInterests(e.target.value)}
                placeholder="e.g., AI, Backend, Cloud, NLP"
                className="input-field"
              />
            </div>
            <button onClick={runRoles} disabled={loading} className="btn-primary">
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Compass className="w-4 h-4" />}
              Compute Career Matches
            </button>
          </div>

          {disclaimer && (
            <p className="text-[11px] text-slate-500">
              {disclaimer} {backend && `(Engine: ${backend})`}
            </p>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {recs.map((r) => (
              <div key={r.role_id} className="card p-5 space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="font-semibold text-base">{r.title}</h3>
                    <p className="text-xs text-slate-500 mt-0.5">{r.summary}</p>
                  </div>
                  <div className="text-right shrink-0">
                    <div className="text-xl font-bold text-brand-600 tabular-nums">{r.compatibility_score}%</div>
                    <div className="text-[10px] text-slate-400">fit</div>
                  </div>
                </div>

                <div className="h-2 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
                  <div className="h-full bg-brand-600 rounded-full" style={{ width: `${r.compatibility_score}%` }} />
                </div>

                <div className="flex flex-wrap gap-1.5">
                  {r.matched_skills.slice(0, 6).map((s) => (
                    <SkillBadge key={s} label={s} variant="matched" />
                  ))}
                  {r.missing_core_skills.slice(0, 4).map((s) => (
                    <SkillBadge key={s} label={`Missing: ${s}`} variant="missing_req" />
                  ))}
                </div>

                {r.roadmap.length > 0 && (
                  <div className="pt-2 border-t border-slate-100 dark:border-slate-800 space-y-1">
                    <div className="text-[11px] font-semibold text-slate-500 uppercase">Next Learning Priorities</div>
                    {r.roadmap.slice(0, 2).map((step) => (
                      <p key={step.step} className="text-xs text-slate-600 dark:text-slate-300">
                        <strong>{step.skill}:</strong> {step.action}
                      </p>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      ) : (
        <div className="space-y-5">
          <div className="space-y-3">
            {jds.map((item, idx) => (
              <div key={idx} className="card p-4 space-y-3">
                <div className="flex flex-wrap gap-3 items-center justify-between">
                  <div className="flex flex-1 gap-3 min-w-[260px]">
                    <input
                      value={item.title}
                      onChange={(e) => setJds((prev) => prev.map((x, i) => (i === idx ? { ...x, title: e.target.value } : x)))}
                      placeholder="Role Title"
                      className="input-field"
                    />
                    <input
                      value={item.company}
                      onChange={(e) => setJds((prev) => prev.map((x, i) => (i === idx ? { ...x, company: e.target.value } : x)))}
                      placeholder="Company (optional)"
                      className="input-field"
                    />
                  </div>
                  {jds.length > 1 && (
                    <button
                      onClick={() => setJds((prev) => prev.filter((_, i) => i !== idx))}
                      className="p-2 text-slate-400 hover:text-rose-600"
                      aria-label="Remove JD"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  )}
                </div>
                <textarea
                  value={item.text}
                  onChange={(e) => setJds((prev) => prev.map((x, i) => (i === idx ? { ...x, text: e.target.value } : x)))}
                  rows={3}
                  placeholder="Paste job description text..."
                  className="input-field text-xs"
                />
              </div>
            ))}
          </div>

          <div className="flex flex-wrap gap-3">
            <button
              type="button"
              onClick={() => setJds((p) => [...p, { title: `Role ${p.length + 1}`, company: '', text: '' }])}
              className="btn-secondary"
            >
              <Plus className="w-4 h-4" /> Add Another JD
            </button>
            <button onClick={runMultiJd} disabled={loading} className="btn-primary">
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Trophy className="w-4 h-4" />}
              Rank Job Descriptions
            </button>
          </div>

          {rankings.length > 0 && (
            <div className="card p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="font-semibold text-sm">Ranked Job Descriptions</h3>
                <span className="text-[11px] text-slate-500">{rankBackend}</span>
              </div>
              <div className="divide-y divide-slate-200 dark:divide-slate-800">
                {rankings.map((r) => (
                  <div key={r.rank} className="py-3 flex flex-wrap items-center justify-between gap-4">
                    <div>
                      <div className="text-sm font-semibold">
                        #{r.rank} {r.title} {r.company && <span className="text-slate-500 font-normal">· {r.company}</span>}
                      </div>
                      <div className="text-xs text-slate-500 mt-0.5">
                        Semantic: {r.semantic_score}% · Skills: {r.skill_score ?? 'N/A'}% · Required Coverage: {r.required_coverage ?? 'N/A'}%
                      </div>
                    </div>
                    <div className="text-xl font-bold text-brand-600 tabular-nums">{r.overall_score}%</div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
