import React, { useState } from 'react'
import { Check, Copy, Edit3, Loader2, ShieldAlert, Sparkles, X } from 'lucide-react'
import { api } from '../lib/api'
import { useAnalysis } from '../context/AnalysisContext'
import { useAuth } from '../context/AuthContext'
import { OptimizerResponse, OptimizerSuggestion } from '../lib/types'
import { EmptyState } from '../components/EmptyState'
import { Link } from 'react-router-dom'

export function OptimizerPage() {
  const { currentAnalysis, addAcceptedSuggestion } = useAnalysis()
  const { aiConsent, setAiConsent } = useAuth()
  const [useGemini, setUseGemini] = useState(false)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<OptimizerResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [decisions, setDecisions] = useState<Record<string, 'accepted' | 'rejected'>>({})
  const [edits, setEdits] = useState<Record<string, string>>({})
  const [editingId, setEditingId] = useState<string | null>(null)
  const [copiedId, setCopiedId] = useState<string | null>(null)

  if (!currentAnalysis) {
    return (
      <EmptyState
        icon={<Sparkles className="w-6 h-6" />}
        title="Analyze a resume first"
        description="The AI Optimizer generates side-by-side improvements grounded strictly in your analyzed resume and target job description."
        actionLabel="Go to Analyze"
        actionTo="/analyze"
      />
    )
  }

  const runOptimize = async () => {
    setError(null)
    setLoading(true)
    try {
      const payload: Record<string, any> = {
        use_gemini: useGemini,
        ai_consent: aiConsent,
      }
      if (currentAnalysis.analysis_id) {
        payload.analysis_id = currentAnalysis.analysis_id
      }
      const res = await api.optimize(payload)
      setResult(res)
      setDecisions({})
      setEdits({})
    } catch (err: any) {
      setError(err.message || 'Optimization failed.')
    } finally {
      setLoading(false)
    }
  }

  const copyText = (s: OptimizerSuggestion) => {
    const txt = edits[s.id] ?? s.suggested_text
    navigator.clipboard.writeText(txt)
    setCopiedId(s.id)
    setTimeout(() => setCopiedId(null), 1500)
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">AI Resume Optimizer</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Side-by-side rewrites with copy, accept, reject, and inline edit controls. Uses bracketed placeholders when facts are missing.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <label className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={useGemini}
              onChange={(e) => setUseGemini(e.target.checked)}
              className="rounded border-slate-300 text-brand-600"
            />
            Use Gemini AI (fallback if unavailable)
          </label>
          <button onClick={runOptimize} disabled={loading} className="btn-primary">
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
            Generate Suggestions
          </button>
          <Link to="/editor" className="btn-secondary">
            Open Resume Editor →
          </Link>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/60 px-4 py-2.5 text-xs text-slate-600 dark:text-slate-300 flex flex-wrap items-center justify-between gap-2">
        <span>
          <strong>Fallback Safety:</strong> When <code className="font-mono text-[11px]">GEMINI_API_KEY</code> is unset or consent is off, ResAi uses its deterministic local rewrite engine and clearly labels the active mode.
        </span>
      </div>

      {useGemini && !aiConsent && (
        <div className="card p-4 border-amber-300 dark:border-amber-700 bg-amber-50 dark:bg-amber-950/20 flex flex-wrap items-center justify-between gap-3 text-xs">
          <div className="flex items-start gap-2">
            <ShieldAlert className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
            <span>
              Sending resume content to the Gemini API requires explicit consent. Click allow to opt in, or keep local deterministic mode active.
            </span>
          </div>
          <button onClick={() => setAiConsent(true)} className="btn-primary py-1.5 px-3 text-xs">
            Allow Gemini Processing
          </button>
        </div>
      )}

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 dark:bg-rose-950/30 p-3 text-xs text-rose-700 dark:text-rose-300">
          {error}
        </div>
      )}

      {result && (
        <div className="space-y-5">
          <div className="card p-5 space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-xs font-semibold uppercase tracking-wide text-brand-600">
                Mode: {result.gemini_used ? 'Gemini AI' : 'Deterministic Local Assistant'}
                {result.fallback_reason && result.fallback_reason !== 'local_mode_selected'
                  ? ` (${result.fallback_reason})`
                  : ''}
              </span>
              <span className="text-[11px] text-slate-500">
                Accepted: {Object.values(decisions).filter((d) => d === 'accepted').length} / {result.suggestions.length}
              </span>
            </div>
            <p className="text-sm">{result.overall_feedback}</p>
            <p className="text-[11px] text-slate-500">{result.grounding_notice}</p>
            {result.prompt_injection_warnings?.length > 0 && (
              <div className="text-xs text-amber-700 dark:text-amber-300 pt-1">
                ⚠ {result.prompt_injection_warnings.join(' ')}
              </div>
            )}
          </div>

          <div className="space-y-4">
            {result.suggestions.map((s) => {
              const status = decisions[s.id]
              const isEditing = editingId === s.id
              const textVal = edits[s.id] ?? s.suggested_text
              return (
                <div
                  key={s.id}
                  className={`card p-5 space-y-3 transition ${
                    status === 'accepted'
                      ? 'border-emerald-300 dark:border-emerald-700'
                      : status === 'rejected'
                      ? 'opacity-60 border-slate-200 dark:border-slate-800'
                      : ''
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <div className="text-sm font-semibold">{s.title}</div>
                      <div className="text-[11px] text-slate-500">
                        {s.section} · {s.category.replace('_', ' ')}
                      </div>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <button
                        onClick={() => setEditingId(isEditing ? null : s.id)}
                        className="btn-secondary py-1 px-2.5 text-xs"
                        title="Edit suggestion"
                      >
                        <Edit3 className="w-3.5 h-3.5" /> {isEditing ? 'Done' : 'Edit'}
                      </button>
                      <button
                        onClick={() => copyText(s)}
                        className="btn-secondary py-1 px-2.5 text-xs"
                        title="Copy suggestion"
                      >
                        {copiedId === s.id ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
                        {copiedId === s.id ? 'Copied' : 'Copy'}
                      </button>
                      <button
                        onClick={() => {
                          setDecisions((d) => ({ ...d, [s.id]: 'accepted' }))
                          addAcceptedSuggestion({ ...s, suggested_text: edits[s.id] ?? s.suggested_text })
                        }}
                        className={`px-2.5 py-1 rounded-lg text-xs font-medium border ${
                          status === 'accepted'
                            ? 'bg-emerald-600 text-white border-emerald-600'
                            : 'border-emerald-300 text-emerald-700 dark:text-emerald-300 hover:bg-emerald-50 dark:hover:bg-emerald-950/30'
                        }`}
                      >
                        Accept
                      </button>
                      <button
                        onClick={() => setDecisions((d) => ({ ...d, [s.id]: 'rejected' }))}
                        className={`px-2.5 py-1 rounded-lg text-xs font-medium border ${
                          status === 'rejected'
                            ? 'bg-slate-600 text-white border-slate-600'
                            : 'border-slate-300 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'
                        }`}
                      >
                        <X className="w-3.5 h-3.5 inline" /> Reject
                      </button>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
                    <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
                      <div className="text-[10px] font-bold uppercase text-slate-400 mb-1">Original</div>
                      <p className="leading-relaxed whitespace-pre-wrap">{s.original_text}</p>
                    </div>
                    <div className="p-3 rounded-lg bg-emerald-50/50 dark:bg-emerald-950/20 border border-emerald-200 dark:border-emerald-800/60">
                      <div className="text-[10px] font-bold uppercase text-emerald-600 dark:text-emerald-400 mb-1">Suggested</div>
                      {isEditing ? (
                        <textarea
                          value={textVal}
                          onChange={(e) => setEdits((prev) => ({ ...prev, [s.id]: e.target.value }))}
                          rows={4}
                          className="input-field text-xs"
                        />
                      ) : (
                        <p className="leading-relaxed whitespace-pre-wrap">{textVal}</p>
                      )}
                    </div>
                  </div>

                  <p className="text-[11px] text-slate-500">
                    <strong>Why:</strong> {s.reason}
                  </p>
                </div>
              )
            })}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            <div className="card p-5 space-y-2">
              <h3 className="text-sm font-semibold">ATS-Friendly Formatting Tips</h3>
              <ul className="list-disc list-inside text-xs text-slate-600 dark:text-slate-300 space-y-1.5">
                {result.ats_formatting_tips.map((t, i) => (
                  <li key={i}>{t}</li>
                ))}
              </ul>
            </div>
            <div className="card p-5 space-y-2">
              <h3 className="text-sm font-semibold">Job Tailoring & Technical Depth</h3>
              <ul className="list-disc list-inside text-xs text-slate-600 dark:text-slate-300 space-y-1.5">
                {result.tailoring_checklist.concat(result.technical_depth_tips).slice(0, 6).map((t, i) => (
                  <li key={i}>{t}</li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
