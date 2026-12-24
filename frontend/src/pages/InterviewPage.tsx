import React, { useState } from 'react'
import { CheckCircle2, Eye, EyeOff, Loader2, MessageSquareCode, Send } from 'lucide-react'
import { api } from '../lib/api'
import { useAnalysis } from '../context/AnalysisContext'
import { useAuth } from '../context/AuthContext'
import { InterviewQuestion } from '../lib/types'
import { EmptyState } from '../components/EmptyState'
import { SkillBadge } from '../components/SkillBadge'

export function InterviewPage() {
  const { currentAnalysis } = useAnalysis()
  const { aiConsent } = useAuth()
  const [difficulty, setDifficulty] = useState<'beginner' | 'intermediate' | 'advanced'>('intermediate')
  const [questions, setQuestions] = useState<InterviewQuestion[]>([])
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [disclaimer, setDisclaimer] = useState<string>('')
  const [loading, setLoading] = useState(false)
  const [revealed, setRevealed] = useState<Record<string, boolean>>({})
  const [answers, setAnswers] = useState<Record<string, string>>({})
  const [evaluations, setEvaluations] = useState<Record<string, any>>({})
  const [evaluatingId, setEvaluatingId] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  if (!currentAnalysis) {
    return (
      <EmptyState
        icon={<MessageSquareCode className="w-6 h-6" />}
        title="Analyze a resume to start mock interviews"
        description="Questions are personalized to your projects, matched stack, missing required skills, and target role."
        actionLabel="Analyze a Resume"
        actionTo="/analyze"
      />
    )
  }

  const handleGenerate = async () => {
    setError(null)
    setLoading(true)
    try {
      const res = await api.generateInterview({
        analysis_id: currentAnalysis.analysis_id,
        difficulty,
        count: 10,
        use_gemini: false,
        ai_consent: aiConsent,
      })
      setQuestions(res.questions || [])
      setSessionId(res.session_id || null)
      setDisclaimer(res.disclaimer || '')
      setRevealed({})
      setEvaluations({})
    } catch (err: any) {
      setError(err.message || 'Could not generate questions.')
    } finally {
      setLoading(false)
    }
  }

  const handleEvaluate = async (q: InterviewQuestion) => {
    const ans = (answers[q.id] || '').trim()
    if (!ans) return
    setEvaluatingId(q.id)
    try {
      const ev = await api.evaluateAnswer({
        session_id: sessionId,
        question_id: q.id,
        question: q.question,
        user_answer: ans,
        suggested_answer: q.suggested_answer,
        concepts_to_revise: q.concepts_to_revise,
        use_gemini: false,
        ai_consent: aiConsent,
      })
      setEvaluations((prev) => ({ ...prev, [q.id]: ev }))
    } catch (err: any) {
      setError(err.message || 'Evaluation failed.')
    } finally {
      setEvaluatingId(null)
    }
  }

  const answeredCount = Object.keys(evaluations).length
  const avgScore = answeredCount
    ? (Object.values(evaluations).reduce((acc, e) => acc + (e.score || 0), 0) / answeredCount).toFixed(1)
    : null

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Interview Preparation</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Practice personalized technical, DSA, project, system design, behavioral, HR, and missing-skill questions.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <select
            value={difficulty}
            onChange={(e) => setDifficulty(e.target.value as any)}
            className="input-field py-2 w-auto"
            aria-label="Difficulty level"
          >
            <option value="beginner">Beginner</option>
            <option value="intermediate">Intermediate</option>
            <option value="advanced">Advanced</option>
          </select>
          <button onClick={handleGenerate} disabled={loading} className="btn-primary">
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <MessageSquareCode className="w-4 h-4" />}
            Generate Pack
          </button>
        </div>
      </div>

      {questions.length > 0 && (
        <>
          <div className="card p-4 flex flex-wrap items-center justify-between gap-4 text-xs">
            <div className="flex items-center gap-4">
              <span>
                Progress: <strong>{answeredCount}/{questions.length}</strong> answered
              </span>
              {avgScore && (
                <span>
                  Practice Avg: <strong className="text-brand-600">{avgScore}/10</strong>
                </span>
              )}
            </div>
            <div className="flex-1 max-w-xs h-2 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
              <div
                className="h-full bg-brand-600 transition-all"
                style={{ width: `${(answeredCount / questions.length) * 100}%` }}
              />
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3 text-xs text-slate-500">
            <span className="px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 font-medium">
              {questions.length > 0 ? 'Personalized local engine active (Gemini optional)' : 'Fallback-ready mock interview mode'}
            </span>
          </div>
          {disclaimer && <p className="text-[11px] text-slate-500">{disclaimer}</p>}

          <div className="space-y-4">
            {questions.map((q, idx) => {
              const ev = evaluations[q.id]
              return (
                <div key={q.id} className="card p-5 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-bold text-slate-400">Q{idx + 1}</span>
                      <SkillBadge label={q.category.replace('_', ' ')} variant="neutral" />
                      <SkillBadge label={q.difficulty} variant="transferable" />
                    </div>
                    <span className="text-[11px] text-slate-500">{q.targeted_from}</span>
                  </div>

                  <p className="text-sm font-semibold">{q.question}</p>

                  <div className="flex flex-wrap gap-1.5">
                    {q.concepts_to_revise.map((c) => (
                      <span key={c} className="text-[10px] px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                        {c}
                      </span>
                    ))}
                  </div>

                  <div className="space-y-2 pt-1">
                    <textarea
                      value={answers[q.id] || ''}
                      onChange={(e) => setAnswers((p) => ({ ...p, [q.id]: e.target.value }))}
                      rows={3}
                      placeholder="Type your mock interview response here..."
                      className="input-field text-xs"
                    />
                    <div className="flex flex-wrap items-center gap-2">
                      <button
                        type="button"
                        onClick={() => handleEvaluate(q)}
                        disabled={evaluatingId === q.id || !(answers[q.id] || '').trim()}
                        className="btn-primary py-1.5 px-3 text-xs"
                      >
                        {evaluatingId === q.id ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Send className="w-3.5 h-3.5" />}
                        Evaluate Answer
                      </button>
                      <button
                        type="button"
                        onClick={() => setRevealed((r) => ({ ...r, [q.id]: !r[q.id] }))}
                        className="btn-secondary py-1.5 px-3 text-xs"
                      >
                        {revealed[q.id] ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                        {revealed[q.id] ? 'Hide Suggested Answer' : 'Show Suggested Answer'}
                      </button>
                    </div>
                  </div>

                  {revealed[q.id] && (
                    <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 text-xs">
                      <div className="font-semibold text-[10px] uppercase text-slate-400 mb-1">Suggested Answer</div>
                      <p className="leading-relaxed">{q.suggested_answer}</p>
                    </div>
                  )}

                  {ev && (
                    <div
                      className={`p-3.5 rounded-lg border text-xs space-y-2 ${
                        ev.on_topic === false
                          ? 'bg-rose-50/70 dark:bg-rose-950/25 border-rose-200 dark:border-rose-800/60'
                          : 'bg-brand-50/50 dark:bg-brand-950/20 border-brand-200 dark:border-brand-800/60'
                      }`}
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-semibold flex items-center gap-1.5">
                          <CheckCircle2 className={`w-4 h-4 ${ev.on_topic === false ? 'text-rose-600' : 'text-brand-600'}`} />
                          {ev.rating}
                        </span>
                        <span className={`font-bold text-sm tabular-nums ${ev.on_topic === false ? 'text-rose-600' : 'text-brand-600'}`}>
                          {ev.score}/10
                        </span>
                      </div>
                      <p className="text-slate-600 dark:text-slate-300">{ev.feedback_summary}</p>
                      {ev.evaluation_breakdown && (
                        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 pt-1 text-[10.5px]">
                          <div className="p-1.5 rounded bg-white/70 dark:bg-slate-900/60 border border-slate-200/70 dark:border-slate-700/70">
                            <span className="text-slate-400 block">Topic Relevance</span>
                            <strong>{ev.evaluation_breakdown.relevance_score}%</strong>
                          </div>
                          <div className="p-1.5 rounded bg-white/70 dark:bg-slate-900/60 border border-slate-200/70 dark:border-slate-700/70">
                            <span className="text-slate-400 block">Reference Match</span>
                            <strong>{ev.evaluation_breakdown.reference_similarity}%</strong>
                          </div>
                          <div className="p-1.5 rounded bg-white/70 dark:bg-slate-900/60 border border-slate-200/70 dark:border-slate-700/70">
                            <span className="text-slate-400 block">Concepts Covered</span>
                            <strong>{ev.evaluation_breakdown.concept_coverage}%</strong>
                          </div>
                          <div className="p-1.5 rounded bg-white/70 dark:bg-slate-900/60 border border-slate-200/70 dark:border-slate-700/70">
                            <span className="text-slate-400 block">Clarity (Gated)</span>
                            <strong>{ev.evaluation_breakdown.clarity_completeness}%</strong>
                          </div>
                        </div>
                      )}
                      {ev.strengths?.length > 0 && (
                        <div className="text-emerald-700 dark:text-emerald-300">
                          <strong>Strengths:</strong> {ev.strengths.join(' · ')}
                        </div>
                      )}
                      {ev.improvements?.length > 0 && (
                        <div className="text-amber-700 dark:text-amber-300">
                          <strong>Improve:</strong> {ev.improvements.join(' · ')}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        </>
      )}

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 dark:bg-rose-950/30 p-3 text-xs text-rose-700 dark:text-rose-300">
          {error}
        </div>
      )}
    </div>
  )
}
