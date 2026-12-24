import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  BarChart,
  Bar,
  Legend,
  XAxis,
  YAxis,
  CartesianGrid,
} from 'recharts'
import { ArrowRight, CheckCircle2, FileCheck2, History, ShieldAlert, Sparkles, Target } from 'lucide-react'
import { api } from '../lib/api'
import { useAnalysis } from '../context/AnalysisContext'
import { AnalysisHistoryItem } from '../lib/types'
import { ScoreRing } from '../components/ScoreRing'
import { SkillBadge } from '../components/SkillBadge'
import { EmptyState } from '../components/EmptyState'

export function DashboardPage() {
  const { currentAnalysis, setCurrentAnalysis } = useAnalysis()
  const [history, setHistory] = useState<AnalysisHistoryItem[]>([])
  const [health, setHealth] = useState<Record<string, any> | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([api.listAnalyses().catch(() => ({ analyses: [] })), api.health().catch(() => null)])
      .then(([histRes, h]) => {
        setHistory(histRes.analyses || [])
        setHealth(h)
        if (!currentAnalysis && histRes.analyses?.length) {
          api.getAnalysis(histRes.analyses[0].id).then((d) => setCurrentAnalysis(d)).catch(() => {})
        }
      })
      .finally(() => setLoading(false))
  }, [])

  const radarData = currentAnalysis
    ? Object.values(currentAnalysis.match.breakdown).map((c) => ({
        subject: c.label.replace(' Similarity', '').replace(' Matching', '').replace(' Relevance', ''),
        score: c.available && c.score !== null ? c.score : 0,
        fullMark: 100,
      }))
    : []

  const trendData = [...history]
    .slice(0, 8)
    .reverse()
    .map((h, i) => ({
      name: h.job_title.slice(0, 14) || `Run ${i + 1}`,
      score: h.overall_score,
      quality: h.quality_score ?? 0,
    }))

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Dashboard</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Overview of your latest resume intelligence run, skill coverage, and progress.
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs">
          {health && (
            <span className="px-2.5 py-1 rounded-full border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300">
              Engine: <strong>{health.embedding_backend}</strong>
            </span>
          )}
          <span
            className={`px-2.5 py-1 rounded-full border text-xs ${
              health?.gemini_configured
                ? 'border-emerald-200 bg-emerald-50 text-emerald-700 dark:bg-emerald-950/30 dark:text-emerald-300 dark:border-emerald-800'
                : 'border-slate-200 bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700'
            }`}
          >
            {health?.gemini_configured ? `Gemini Ready (${health.gemini_model || 'configured'})` : 'Local Fallback Active'}
          </span>
        </div>
      </div>

      {!loading && !currentAnalysis ? (
        <EmptyState
          icon={<FileCheck2 className="w-6 h-6" />}
          title="No resume analysis yet"
          description="Upload a PDF, DOCX, or TXT resume with a job description to see explainable scores, skill gaps, and AI coaching."
          actionLabel="Analyze Your First Resume"
          actionTo="/analyze"
        />
      ) : currentAnalysis ? (
        <>
          {/* KPI strip */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="card p-5 md:col-span-1 flex flex-col items-center justify-center">
              <ScoreRing
                score={currentAnalysis.match.overall_score}
                size={132}
                strokeWidth={11}
                label={currentAnalysis.match.match_tier}
              />
              <p className="text-[11px] text-center text-slate-500 mt-2">Estimated relevance score</p>
            </div>

            <div className="card p-5 md:col-span-3 flex flex-col justify-between gap-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Latest Analysis</p>
                  <h2 className="text-lg font-bold mt-0.5">{currentAnalysis.job_title}</h2>
                  <p className="text-xs text-slate-500 mt-0.5">
                    {currentAnalysis.company || currentAnalysis.match.jd_analysis.role_category} ·{' '}
                    {currentAnalysis.match.jd_analysis.seniority_level} level ·{' '}
                    {currentAnalysis.match.embedding_backend}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Link to="/skills" className="btn-secondary text-xs py-1.5 px-3">
                    <Target className="w-3.5 h-3.5" /> Skill Gap
                  </Link>
                  <Link to="/optimizer" className="btn-primary text-xs py-1.5 px-3">
                    <Sparkles className="w-3.5 h-3.5" /> Optimize
                  </Link>
                </div>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                {[
                  {
                    label: 'Required Coverage',
                    value:
                      currentAnalysis.match.coverage.required_skill_coverage !== null
                        ? `${currentAnalysis.match.coverage.required_skill_coverage}%`
                        : 'N/A',
                    accent: 'text-emerald-600 dark:text-emerald-400',
                  },
                  {
                    label: 'Preferred Coverage',
                    value:
                      currentAnalysis.match.coverage.preferred_skill_coverage !== null
                        ? `${currentAnalysis.match.coverage.preferred_skill_coverage}%`
                        : 'N/A',
                    accent: 'text-amber-600 dark:text-amber-400',
                  },
                  {
                    label: 'Resume Quality',
                    value: `${currentAnalysis.quality.quality_score}/100`,
                    accent: 'text-brand-600 dark:text-brand-400',
                  },
                  {
                    label: 'Missing Required',
                    value: String(currentAnalysis.match.skill_gap.missing_required_skills.length),
                    accent: 'text-rose-600 dark:text-rose-400',
                  },
                ].map((kpi) => (
                  <div key={kpi.label} className="rounded-lg bg-slate-50 dark:bg-slate-800/60 p-3">
                    <div className="text-[11px] text-slate-500">{kpi.label}</div>
                    <div className={`text-xl font-bold mt-0.5 tabular-nums ${kpi.accent}`}>{kpi.value}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Radar + Skills */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="card p-5">
              <h3 className="font-semibold text-sm mb-4">Scoring Dimensions Radar</h3>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <RadarChart data={radarData}>
                    <PolarGrid stroke="#94a3b8" strokeOpacity={0.3} />
                    <PolarAngleAxis dataKey="subject" tick={{ fill: '#64748b', fontSize: 11 }} />
                    <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fill: '#94a3b8', fontSize: 10 }} />
                    <Radar name="Score" dataKey="score" stroke="#2563eb" strokeWidth={2} fill="#2563eb" fillOpacity={0.32} isAnimationActive={false} />
                    <Tooltip contentStyle={{ borderRadius: 8, fontSize: 12, border: '1px solid #cbd5e1' }} />
                  </RadarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card p-5 space-y-4">
              <h3 className="font-semibold text-sm">Skill Coverage Snapshot</h3>
              <div>
                <div className="flex items-center gap-1.5 text-xs font-semibold text-emerald-600 dark:text-emerald-400 mb-2">
                  <CheckCircle2 className="w-3.5 h-3.5" /> Matched Skills ({currentAnalysis.match.skill_gap.matched_skills.length})
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {currentAnalysis.match.skill_gap.matched_skills.slice(0, 14).map((s) => (
                    <SkillBadge key={s.canonical} label={s.display_name} variant="matched" />
                  ))}
                  {currentAnalysis.match.skill_gap.matched_skills.length === 0 && (
                    <span className="text-xs text-slate-500">No overlapping skills detected yet.</span>
                  )}
                </div>
              </div>
              <div>
                <div className="flex items-center gap-1.5 text-xs font-semibold text-rose-600 dark:text-rose-400 mb-2">
                  <ShieldAlert className="w-3.5 h-3.5" /> Missing Required ({currentAnalysis.match.skill_gap.missing_required_skills.length})
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {currentAnalysis.match.skill_gap.missing_required_skills.slice(0, 12).map((s) => (
                    <SkillBadge key={s.canonical} label={s.display_name} variant="missing_req" />
                  ))}
                  {currentAnalysis.match.skill_gap.missing_required_skills.length === 0 && (
                    <span className="text-xs text-slate-500">All detected required technical skills appear covered!</span>
                  )}
                </div>
              </div>
              <Link to="/skills" className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:underline pt-1">
                View full evidence & learning roadmap <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>
          </div>

          {/* Trend chart */}
          {trendData.length > 1 && (
            <div className="card p-5">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-semibold text-sm flex items-center gap-2">
                  <History className="w-4 h-4 text-brand-600" /> Recent Analysis Comparison
                </h3>
                <Link to="/history" className="text-xs text-brand-600 font-semibold hover:underline">
                  View all history
                </Link>
              </div>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={trendData}>
                    <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                    <XAxis dataKey="name" tick={{ fontSize: 11, fill: '#64748b' }} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: '#64748b' }} />
                    <Tooltip contentStyle={{ borderRadius: 8, fontSize: 12, backgroundColor: 'rgba(15,23,42,0.92)', color: '#f8fafc', border: '1px solid #334155' }} />
                    <Legend wrapperStyle={{ fontSize: 11 }} />
                    <Bar dataKey="score" name="Match Score" fill="#3b82f6" radius={[4, 4, 0, 0]} isAnimationActive={false} />
                    <Bar dataKey="quality" name="Quality Score" fill="#10b981" radius={[4, 4, 0, 0]} isAnimationActive={false} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}
        </>
      ) : null}
    </div>
  )
}
