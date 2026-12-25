import React, { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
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
import {
  ArrowRight,
  Bot,
  Briefcase,
  CheckCircle2,
  FileCheck2,
  FileEdit,
  FileText,
  History,
  Info,
  MessageSquareCode,
  RefreshCw,
  ShieldAlert,
  Sparkles,
  Target,
  Upload,
} from 'lucide-react'
import { api } from '../lib/api'
import { useAnalysis } from '../context/AnalysisContext'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { AnalysisHistoryItem } from '../lib/types'
import { ScoreRing } from '../components/ScoreRing'
import { SkillBadge } from '../components/SkillBadge'
import { LoadingSkeleton } from '../components/EmptyState'

const ALLOWED_EXTS = ['.pdf', '.docx', '.txt']
const MAX_BYTES = 10 * 1024 * 1024

const FEATURE_CARDS = [
  {
    to: '/skills',
    icon: Target,
    title: 'Skill Gap Analysis',
    desc: 'Compare required vs. preferred skills with exact resume evidence.',
  },
  {
    to: '/editor',
    icon: FileEdit,
    title: 'Resume Editor',
    desc: 'Edit sections live with A4 preview and ATS-friendly PDF/DOCX export.',
  },
  {
    to: '/jobs',
    icon: Briefcase,
    title: 'Job Discovery',
    desc: 'Search live internships and full-time roles ranked to your resume.',
  },
  {
    to: '/interview',
    icon: MessageSquareCode,
    title: 'Interview Preparation',
    desc: 'Practice targeted mock questions with context-aware feedback.',
  },
  {
    to: '/cover-letter',
    icon: FileText,
    title: 'Cover Letter Generator',
    desc: 'Draft grounded, role-specific cover letters in three tones.',
  },
  {
    to: '/assistant',
    icon: Bot,
    title: 'AI Career Assistant',
    desc: 'Ask questions backed by your actual resume and job description.',
  },
]

export function DashboardPage() {
  const { user } = useAuth()
  const { currentAnalysis, setCurrentAnalysis } = useAnalysis()
  const toast = useToast()
  const navigate = useNavigate()
  const fileInputRef = useRef<HTMLInputElement>(null)

  const [history, setHistory] = useState<AnalysisHistoryItem[]>([])
  const [health, setHealth] = useState<Record<string, any> | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [dragging, setDragging] = useState(false)
  const [openingId, setOpeningId] = useState<string | null>(null)

  const firstName = user?.full_name?.trim().split(/\s+/)[0] || null

  const currentAnalysisRef = useRef(currentAnalysis)
  currentAnalysisRef.current = currentAnalysis

  const loadDashboard = useCallback(async () => {
    setError(null)
    setLoading(true)
    try {
      const [histRes, healthRes] = await Promise.all([
        api.listAnalyses(),
        api.health().catch(() => null),
      ])
      const rows: AnalysisHistoryItem[] = histRes.analyses || []
      setHistory(rows)
      setHealth(healthRes)
      if (!currentAnalysisRef.current && rows.length > 0) {
        try {
          const latest = await api.getAnalysis(rows[0].id)
          setCurrentAnalysis(latest)
        } catch {
          // keep history visible even if loading latest detail fails
        }
      }
    } catch (err: any) {
      setError(err?.message || 'Could not load your dashboard data.')
    } finally {
      setLoading(false)
    }
  }, [setCurrentAnalysis])

  useEffect(() => {
    loadDashboard()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user?.id])

  const handleSelectedFile = (file: File | undefined | null) => {
    if (!file) return
    const lower = file.name.toLowerCase()
    const validExt = ALLOWED_EXTS.some((ext) => lower.endsWith(ext))
    if (!validExt) {
      toast.error('Unsupported file format. Please upload a PDF, DOCX, or TXT resume.')
      return
    }
    if (file.size > MAX_BYTES) {
      toast.error('File exceeds the 10 MB limit. Please upload a smaller resume.')
      return
    }
    if (file.size === 0) {
      toast.error('The selected file is empty.')
      return
    }
    navigate('/analyze', { state: { prefillFile: file } })
  }

  const reopenAnalysis = async (id: string) => {
    setOpeningId(id)
    try {
      const data = await api.getAnalysis(id)
      setCurrentAnalysis(data)
      toast.success('Loaded analysis into workspace.')
    } catch (err: any) {
      toast.error(err?.message || 'Could not open that analysis.')
    } finally {
      setOpeningId(null)
    }
  }

  const semanticScore = currentAnalysis?.match?.breakdown?.semantic_similarity?.score ?? null
  const radarData = currentAnalysis
    ? Object.values(currentAnalysis.match.breakdown).map((c) => ({
        subject: c.label
          .replace('Semantic Similarity', 'Semantic')
          .replace('Technical Skill Matching', 'Skills')
          .replace('Experience Relevance', 'Experience')
          .replace('Project Relevance', 'Projects')
          .replace('Keyword Matching', 'Keywords')
          .replace('Resume Structure', 'Structure'),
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

  const hasData = Boolean(currentAnalysis)
  const greeting = firstName
    ? hasData || history.length > 0
      ? `Welcome back, ${firstName}`
      : `Welcome, ${firstName}`
    : 'Dashboard'

  const topRecommendations = currentAnalysis
    ? [
        ...(currentAnalysis.match.skill_gap.improvement_priorities || []).slice(0, 2).map((p) => ({
          title: `Add evidence for ${p.skill}`,
          detail: p.recommendation,
          tag: p.priority,
        })),
        ...(currentAnalysis.quality.issues || []).slice(0, 2).map((iss) => ({
          title: iss.title,
          detail: iss.suggestion,
          tag: iss.severity,
        })),
      ].slice(0, 4)
    : []

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">{greeting}</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            {hasData
              ? 'Your latest resume match, skill gaps, and actionable next steps.'
              : 'Upload your first resume to unlock explainable matching and career tools.'}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          {health && (
            <span className="px-2.5 py-1 rounded-full border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300">
              Engine: <strong>{health.embedding_backend}</strong>
            </span>
          )}
          {health && (
            <span
              className={`px-2.5 py-1 rounded-full border text-xs ${
                health.gemini_configured
                  ? 'border-emerald-200 bg-emerald-50 text-emerald-700 dark:bg-emerald-950/30 dark:text-emerald-300 dark:border-emerald-800'
                  : 'border-slate-200 bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700'
              }`}
            >
              {health.gemini_configured ? 'Gemini Available' : 'Local Fallback Mode'}
            </span>
          )}
        </div>
      </div>

      {/* Error state with retry */}
      {error && (
        <div
          role="alert"
          className="card p-4 border-rose-200 dark:border-rose-800 bg-rose-50/70 dark:bg-rose-950/20 flex flex-wrap items-center justify-between gap-3"
        >
          <span className="text-xs text-rose-700 dark:text-rose-300">{error}</span>
          <button type="button" onClick={loadDashboard} className="btn-secondary text-xs py-1.5 px-3">
            <RefreshCw className="w-3.5 h-3.5" /> Retry
          </button>
        </div>
      )}

      {loading ? (
        <LoadingSkeleton rows={4} />
      ) : !currentAnalysis ? (
        /* ---------- NEW USER EMPTY STATE (ZERO FAKE DATA) ---------- */
        <div className="space-y-6">
          <div className="card p-6 sm:p-8 grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
            <div className="lg:col-span-6 space-y-4">
              <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-brand-50 dark:bg-brand-600/15 text-brand-700 dark:text-brand-300 text-xs font-semibold">
                <FileCheck2 className="w-3.5 h-3.5" /> Start here
              </div>
              <h2 className="text-xl sm:text-2xl font-bold tracking-tight">
                Upload your first resume to get real insights
              </h2>
              <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                Drop a PDF, DOCX, or TXT resume to measure estimated ATS-style compatibility, semantic alignment, missing skills, and resume quality — all backed by excerpts from your actual document.
              </p>
              <div className="flex flex-wrap gap-3 pt-1">
                <Link to="/analyze" className="btn-primary px-5 py-2.5 text-sm">
                  Upload Your First Resume <ArrowRight className="w-4 h-4" />
                </Link>
                <Link to="/jobs" className="btn-secondary px-4 py-2.5 text-sm">
                  <Briefcase className="w-4 h-4" /> Explore Live Jobs
                </Link>
              </div>
            </div>

            <div className="lg:col-span-6">
              <div
                onDragOver={(e) => {
                  e.preventDefault()
                  setDragging(true)
                }}
                onDragLeave={() => setDragging(false)}
                onDrop={(e) => {
                  e.preventDefault()
                  setDragging(false)
                  handleSelectedFile(e.dataTransfer.files?.[0])
                }}
                onClick={() => fileInputRef.current?.click()}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault()
                    fileInputRef.current?.click()
                  }
                }}
                role="button"
                tabIndex={0}
                aria-label="Drag and drop resume file to start analysis"
                className={`border-2 border-dashed rounded-xl p-8 sm:p-10 text-center cursor-pointer transition-colors focus:outline-none focus:ring-2 focus:ring-brand-500 ${
                  dragging
                    ? 'border-brand-500 bg-brand-50/70 dark:bg-brand-950/30'
                    : 'border-slate-300 dark:border-slate-700 hover:border-brand-400 hover:bg-slate-50 dark:hover:bg-slate-800/40'
                }`}
              >
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".pdf,.docx,.txt"
                  className="hidden"
                  onChange={(e) => handleSelectedFile(e.target.files?.[0])}
                />
                <div className="w-12 h-12 rounded-xl bg-brand-50 dark:bg-brand-600/15 text-brand-600 dark:text-brand-400 flex items-center justify-center mx-auto mb-3">
                  <Upload className="w-6 h-6" />
                </div>
                <p className="text-sm font-semibold">Drag & drop your resume here</p>
                <p className="text-xs text-slate-500 mt-1">or click to browse · PDF, DOCX, TXT (max 10 MB)</p>
              </div>
            </div>
          </div>

          <div className="space-y-3">
            <h3 className="text-sm font-semibold text-slate-700 dark:text-slate-300">Explore ResAi tools</h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {FEATURE_CARDS.map(({ to, icon: Icon, title, desc }) => (
                <Link
                  key={to}
                  to={to}
                  className="card p-4 hover:border-brand-300 dark:hover:border-brand-700 transition-colors group"
                >
                  <div className="flex items-start gap-3">
                    <div className="w-9 h-9 rounded-lg bg-brand-50 dark:bg-brand-600/15 text-brand-600 dark:text-brand-400 flex items-center justify-center shrink-0">
                      <Icon className="w-4 h-4" />
                    </div>
                    <div className="min-w-0">
                      <h4 className="text-sm font-semibold group-hover:text-brand-600 transition-colors flex items-center gap-1">
                        {title}
                        <ArrowRight className="w-3.5 h-3.5 opacity-0 -translate-x-1 group-hover:opacity-100 group-hover:translate-x-0 transition-all" />
                      </h4>
                      <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 leading-relaxed">{desc}</p>
                    </div>
                  </div>
                </Link>
              ))}
            </div>
          </div>
        </div>
      ) : (
        /* ---------- EXISTING USER DASHBOARD (REAL SAVED DATA) ---------- */
        <div className="space-y-6">
          {/* Disclaimer banner */}
          <div className="rounded-xl border border-brand-200 dark:border-brand-800/60 bg-brand-50/50 dark:bg-brand-950/20 px-4 py-2.5 text-xs text-slate-700 dark:text-slate-300 flex items-start gap-2">
            <Info className="w-4 h-4 text-brand-600 shrink-0 mt-0.5" />
            <span>
              Scores below are <strong>estimated relevance indicators</strong> — not official employer ATS decisions or guaranteed hiring probabilities.
            </span>
          </div>

          {/* Primary KPI Row */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
            <div className="card p-5 lg:col-span-3 flex flex-col items-center justify-center">
              <ScoreRing
                score={currentAnalysis.match.overall_score}
                size={132}
                strokeWidth={11}
                label={currentAnalysis.match.match_tier}
              />
              <p className="text-[11px] font-medium text-slate-500 mt-2 text-center">
                ATS-Style Compatibility (Estimated)
              </p>
            </div>

            <div className="card p-5 lg:col-span-9 flex flex-col justify-between gap-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">Latest Analysis</p>
                  <h2 className="text-lg font-bold mt-0.5">{currentAnalysis.job_title}</h2>
                  <p className="text-xs text-slate-500 mt-0.5">
                    {currentAnalysis.company || currentAnalysis.match.jd_analysis.role_category} ·{' '}
                    {currentAnalysis.match.jd_analysis.seniority_level} level
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Link to="/analyze" className="btn-secondary text-xs py-1.5 px-3">
                    <Upload className="w-3.5 h-3.5" /> New Analysis
                  </Link>
                  <Link to="/optimizer" className="btn-primary text-xs py-1.5 px-3">
                    <Sparkles className="w-3.5 h-3.5" /> Optimize Resume
                  </Link>
                </div>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <div className="rounded-lg bg-slate-50 dark:bg-slate-800/60 p-3">
                  <div className="text-[11px] text-slate-500">Semantic Match</div>
                  <div className="text-xl font-bold text-indigo-600 dark:text-indigo-400 mt-0.5 tabular-nums">
                    {semanticScore !== null ? `${semanticScore}%` : 'N/A'}
                  </div>
                  <div className="text-[10px] text-slate-400">Meaning alignment</div>
                </div>
                <div className="rounded-lg bg-slate-50 dark:bg-slate-800/60 p-3">
                  <div className="text-[11px] text-slate-500">Resume Quality</div>
                  <div className="text-xl font-bold text-brand-600 dark:text-brand-400 mt-0.5 tabular-nums">
                    {currentAnalysis.quality.quality_score}/100
                  </div>
                  <div className="text-[10px] text-slate-400">Structure & clarity</div>
                </div>
                <div className="rounded-lg bg-slate-50 dark:bg-slate-800/60 p-3">
                  <div className="text-[11px] text-slate-500">Required Skills</div>
                  <div className="text-xl font-bold text-emerald-600 dark:text-emerald-400 mt-0.5 tabular-nums">
                    {currentAnalysis.match.coverage.required_skill_coverage !== null
                      ? `${currentAnalysis.match.coverage.required_skill_coverage}%`
                      : 'N/A'}
                  </div>
                  <div className="text-[10px] text-slate-400">Coverage</div>
                </div>
                <div className="rounded-lg bg-slate-50 dark:bg-slate-800/60 p-3">
                  <div className="text-[11px] text-slate-500">Missing Required</div>
                  <div className="text-xl font-bold text-rose-600 dark:text-rose-400 mt-0.5 tabular-nums">
                    {currentAnalysis.match.skill_gap.missing_required_skills.length}
                  </div>
                  <div className="text-[10px] text-slate-400">Skill gaps</div>
                </div>
              </div>
            </div>
          </div>

          {/* Quick Actions */}
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
            {[
              { to: '/jobs', icon: Briefcase, label: 'Find Matching Jobs' },
              { to: '/editor', icon: FileEdit, label: 'Resume Editor' },
              { to: '/interview', icon: MessageSquareCode, label: 'Interview Prep' },
              { to: '/cover-letter', icon: FileText, label: 'Cover Letter' },
              { to: '/assistant', icon: Bot, label: 'AI Assistant' },
            ].map(({ to, icon: Icon, label }) => (
              <Link
                key={to}
                to={to}
                className="card px-3.5 py-3 flex items-center gap-2.5 text-xs font-semibold text-slate-700 dark:text-slate-200 hover:border-brand-400 hover:text-brand-600 transition-colors"
              >
                <Icon className="w-4 h-4 text-brand-600 dark:text-brand-400 shrink-0" />
                <span className="truncate">{label}</span>
              </Link>
            ))}
          </div>

          {/* Radar + Skills */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="card p-5">
              <h3 className="font-semibold text-sm mb-3">Scoring Dimensions Breakdown</h3>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <RadarChart data={radarData} outerRadius="68%">
                    <PolarGrid stroke="#94a3b8" strokeOpacity={0.3} />
                    <PolarAngleAxis dataKey="subject" tick={{ fill: '#64748b', fontSize: 11 }} />
                    <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fill: '#94a3b8', fontSize: 10 }} />
                    <Radar name="Score" dataKey="score" stroke="#2563eb" strokeWidth={2} fill="#2563eb" fillOpacity={0.3} isAnimationActive={false} />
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
                View full evidence & priorities <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>
          </div>

          {/* Recommendations + Recent History */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="card p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="font-semibold text-sm flex items-center gap-2">
                  <Sparkles className="w-4 h-4 text-brand-600" /> Recommended Improvements
                </h3>
                <Link to="/optimizer" className="text-xs font-semibold text-brand-600 hover:underline">
                  Open Optimizer
                </Link>
              </div>
              {topRecommendations.length === 0 ? (
                <p className="text-xs text-slate-500">No major gaps flagged in your latest analysis.</p>
              ) : (
                <ul className="space-y-2.5">
                  {topRecommendations.map((rec, i) => (
                    <li key={i} className="rounded-lg bg-slate-50 dark:bg-slate-800/60 p-3 text-xs space-y-1">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-slate-800 dark:text-slate-100">{rec.title}</span>
                        <span className="text-[10px] uppercase font-bold px-1.5 py-0.5 rounded bg-brand-100 text-brand-700 dark:bg-brand-950 dark:text-brand-300 shrink-0">
                          {rec.tag}
                        </span>
                      </div>
                      <p className="text-slate-600 dark:text-slate-400 leading-relaxed">{rec.detail}</p>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="card p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="font-semibold text-sm flex items-center gap-2">
                  <History className="w-4 h-4 text-brand-600" /> Recent Analysis History
                </h3>
                <Link to="/history" className="text-xs font-semibold text-brand-600 hover:underline">
                  View all
                </Link>
              </div>
              {history.length === 0 ? (
                <p className="text-xs text-slate-500">No saved analyses yet.</p>
              ) : (
                <ul className="divide-y divide-slate-100 dark:divide-slate-800">
                  {history.slice(0, 5).map((item) => (
                    <li key={item.id} className="py-2.5 flex items-center justify-between gap-3">
                      <div className="min-w-0">
                        <p className="text-xs font-semibold truncate">{item.job_title}</p>
                        <p className="text-[11px] text-slate-500 truncate">
                          {item.company || 'Target Role'} · Quality {item.quality_score ?? '—'}/100
                        </p>
                      </div>
                      <div className="flex items-center gap-2 shrink-0">
                        <span className="text-xs font-bold text-brand-600 tabular-nums">{item.overall_score}%</span>
                        <button
                          type="button"
                          onClick={() => reopenAnalysis(item.id)}
                          disabled={openingId === item.id}
                          className="btn-secondary py-1 px-2.5 text-[11px]"
                        >
                          {openingId === item.id ? 'Loading...' : 'Open'}
                        </button>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          {/* Trend chart */}
          {trendData.length > 1 && (
            <div className="card p-5">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-semibold text-sm flex items-center gap-2">
                  <History className="w-4 h-4 text-brand-600" /> Score Trend Across Recent Runs
                </h3>
                <Link to="/compare" className="text-xs text-brand-600 font-semibold hover:underline">
                  Compare versions
                </Link>
              </div>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={trendData}>
                    <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                    <XAxis dataKey="name" tick={{ fontSize: 11, fill: '#64748b' }} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: '#64748b' }} />
                    <Tooltip
                      contentStyle={{
                        borderRadius: 8,
                        fontSize: 12,
                        backgroundColor: 'rgba(15,23,42,0.92)',
                        color: '#f8fafc',
                        border: '1px solid #334155',
                      }}
                    />
                    <Legend wrapperStyle={{ fontSize: 11 }} />
                    <Bar dataKey="score" name="Match Score" fill="#3b82f6" radius={[4, 4, 0, 0]} isAnimationActive={false} />
                    <Bar dataKey="quality" name="Quality Score" fill="#10b981" radius={[4, 4, 0, 0]} isAnimationActive={false} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
