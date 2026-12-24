import React, { useState } from 'react'
import { Bot, CheckCircle2, Loader2, Send, Sparkles, User } from 'lucide-react'
import { api } from '../lib/api'
import { useAnalysis } from '../context/AnalysisContext'
import { useAuth } from '../context/AuthContext'
import { EmptyState } from '../components/EmptyState'

interface ChatMsg {
  role: 'user' | 'assistant'
  text: string
  confirmed_facts?: string[]
  suggestions?: string[]
  mode?: string
}

const QUICK_PROMPTS = [
  'Why is my resume score low?',
  'Which skills should I learn first?',
  'How can I improve my projects section?',
  'Am I suitable for this software engineering role?',
  'Which interview questions should I prepare?',
  'How can I improve my bullet points?',
]

export function AssistantPage() {
  const { currentAnalysis } = useAnalysis()
  const { aiConsent } = useAuth()
  const [messages, setMessages] = useState<ChatMsg[]>([
    {
      role: 'assistant',
      text: 'Hi! Ask me anything about your analyzed resume, skill gaps, project improvements, or interview readiness. Every response separates confirmed evidence from suggested actions.',
    },
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [useGemini, setUseGemini] = useState(false)

  if (!currentAnalysis?.analysis_id) {
    return (
      <EmptyState
        icon={<Bot className="w-6 h-6" />}
        title="Analyze a resume to start chatting"
        description="The AI Assistant is grounded strictly in your analyzed resume, skill-gap evidence, and target job description."
        actionLabel="Analyze a Resume"
        actionTo="/analyze"
      />
    )
  }

  const sendQuestion = async (q: string) => {
    const trimmed = q.trim()
    if (!trimmed || loading) return
    setMessages((prev) => [...prev, { role: 'user', text: trimmed }])
    setInput('')
    setLoading(true)
    try {
      const res = await api.resumeChat({
        analysis_id: currentAnalysis.analysis_id!,
        question: trimmed,
        use_gemini: useGemini,
        ai_consent: aiConsent,
      })
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: res.reply,
          confirmed_facts: res.confirmed_facts,
          suggestions: res.suggestions,
          mode: res.mode,
        },
      ])
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', text: `Error: ${err.message || 'Could not process your question.'}` },
      ])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-4xl mx-auto space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Resume AI Assistant</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Grounded Q&A for <strong>{currentAnalysis.job_title}</strong> — separates verified facts from advice.
          </p>
        </div>
        <label className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300 cursor-pointer">
          <input type="checkbox" checked={useGemini} onChange={(e) => setUseGemini(e.target.checked)} className="rounded border-slate-300 text-brand-600" />
          Use Gemini AI (fallback if unavailable)
        </label>
      </div>

      <div className="flex flex-wrap gap-2">
        {QUICK_PROMPTS.map((q) => (
          <button
            key={q}
            type="button"
            onClick={() => sendQuestion(q)}
            disabled={loading}
            className="text-xs px-3 py-1.5 rounded-full border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 hover:border-brand-400 hover:text-brand-600 transition"
          >
            {q}
          </button>
        ))}
      </div>

      <div className="card p-5 space-y-4 min-h-[420px] max-h-[540px] overflow-y-auto">
        {messages.map((m, idx) => (
          <div key={idx} className={`flex gap-3 ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            {m.role === 'assistant' && (
              <div className="w-8 h-8 rounded-lg bg-brand-600 text-white flex items-center justify-center shrink-0">
                <Bot className="w-4 h-4" />
              </div>
            )}
            <div
              className={`max-w-[85%] rounded-xl px-4 py-3 text-sm space-y-2.5 ${
                m.role === 'user'
                  ? 'bg-brand-600 text-white'
                  : 'bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700'
              }`}
            >
              <p className="leading-relaxed whitespace-pre-wrap">{m.text.replace(/\*\*/g, '')}</p>
              {m.confirmed_facts && m.confirmed_facts.length > 0 && (
                <div className="pt-2 border-t border-slate-200 dark:border-slate-700 text-xs space-y-1">
                  <div className="font-semibold text-emerald-700 dark:text-emerald-400 flex items-center gap-1">
                    <CheckCircle2 className="w-3.5 h-3.5" /> Confirmed Facts
                  </div>
                  <ul className="list-disc list-inside text-slate-600 dark:text-slate-300 space-y-0.5">
                    {m.confirmed_facts.map((f, i) => (
                      <li key={i}>{f}</li>
                    ))}
                  </ul>
                </div>
              )}
              {m.suggestions && m.suggestions.length > 0 && (
                <div className="pt-1.5 text-xs space-y-1">
                  <div className="font-semibold text-brand-700 dark:text-brand-400 flex items-center gap-1">
                    <Sparkles className="w-3.5 h-3.5" /> Suggested Actions
                  </div>
                  <ul className="list-disc list-inside text-slate-600 dark:text-slate-300 space-y-0.5">
                    {m.suggestions.map((s, i) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ul>
                </div>
              )}
              {m.mode && (
                <div className="text-[10px] text-slate-400 pt-1">
                  Engine: {m.mode === 'gemini_ai' ? 'Gemini AI' : 'Grounded Local Assistant'}
                </div>
              )}
            </div>
            {m.role === 'user' && (
              <div className="w-8 h-8 rounded-lg bg-slate-200 dark:bg-slate-700 flex items-center justify-center shrink-0">
                <User className="w-4 h-4" />
              </div>
            )}
          </div>
        ))}
        {loading && (
          <div className="flex items-center gap-2 text-xs text-slate-500">
            <Loader2 className="w-4 h-4 animate-spin text-brand-600" /> Thinking with your resume evidence...
          </div>
        )}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault()
          sendQuestion(input)
        }}
        className="flex gap-2"
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about your score, skill gaps, projects, bullet points, or interview readiness..."
          className="input-field flex-1"
        />
        <button type="submit" disabled={loading || !input.trim()} className="btn-primary px-5">
          <Send className="w-4 h-4" /> Ask
        </button>
      </form>
    </div>
  )
}
