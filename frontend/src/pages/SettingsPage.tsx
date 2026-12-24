import React, { useState } from 'react'
import { RotateCcw, Save, SlidersHorizontal } from 'lucide-react'
import { useAnalysis } from '../context/AnalysisContext'
import { useTheme } from '../context/ThemeContext'
import { useAuth } from '../context/AuthContext'
import { api } from '../lib/api'

const WEIGHT_LABELS: Array<{ key: string; label: string; desc: string }> = [
  { key: 'semantic_similarity', label: 'Semantic Similarity', desc: 'Sentence-BERT dense embedding alignment' },
  { key: 'technical_skills', label: 'Technical Skill Matching', desc: 'Required (80%) + preferred (20%) coverage' },
  { key: 'experience_relevance', label: 'Experience Relevance', desc: 'Section semantics & duration alignment' },
  { key: 'project_relevance', label: 'Project Relevance', desc: 'Hands-on project alignment to JD' },
  { key: 'keyword_matching', label: 'Keyword Matching', desc: 'TF-IDF n-gram + top keyword coverage' },
  { key: 'resume_structure', label: 'Resume Structure', desc: 'Completeness of standard ATS sections' },
]

const DEFAULTS: Record<string, number> = {
  semantic_similarity: 0.30,
  technical_skills: 0.30,
  experience_relevance: 0.15,
  project_relevance: 0.10,
  keyword_matching: 0.10,
  resume_structure: 0.05,
}

export function SettingsPage() {
  const { customWeights, setCustomWeights } = useAnalysis()
  const { theme, toggleTheme } = useTheme()
  const { user, aiConsent, setAiConsent } = useAuth()
  const [draft, setDraft] = useState<Record<string, number>>({ ...customWeights })
  const [savedMsg, setSavedMsg] = useState<string | null>(null)

  const total = Object.values(draft).reduce((a, b) => a + b, 0)

  const handleSave = async () => {
    const norm: Record<string, number> = {}
    const denom = total > 0 ? total : 1
    for (const k of Object.keys(draft)) {
      norm[k] = Number((draft[k] / denom).toFixed(4))
    }
    setDraft(norm)
    setCustomWeights(norm)
    if (user) {
      await api.updateSettings({ preferred_weights: norm }).catch(() => {})
    }
    setSavedMsg('Scoring weights normalized and saved.')
    setTimeout(() => setSavedMsg(null), 2500)
  }

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Settings</h1>
        <p className="text-sm text-slate-500 mt-1">Customize hybrid scoring weights, appearance, and AI privacy preferences.</p>
      </div>

      <div className="card p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="font-semibold text-sm flex items-center gap-2">
            <SlidersHorizontal className="w-4 h-4 text-brand-600" /> Configurable Scoring Weights
          </h2>
          <span className="text-xs text-slate-500 tabular-nums">Sum: {(total * 100).toFixed(0)}% (auto-normalized on save)</span>
        </div>

        <div className="space-y-4">
          {WEIGHT_LABELS.map(({ key, label, desc }) => (
            <div key={key} className="space-y-1">
              <div className="flex items-center justify-between text-xs">
                <div>
                  <span className="font-semibold">{label}</span>
                  <span className="text-slate-500 ml-2">{desc}</span>
                </div>
                <span className="font-mono font-bold tabular-nums">{Math.round((draft[key] ?? 0) * 100)}%</span>
              </div>
              <input
                type="range"
                min={0}
                max={60}
                step={5}
                value={Math.round((draft[key] ?? 0) * 100)}
                onChange={(e) => setDraft((prev) => ({ ...prev, [key]: Number(e.target.value) / 100 }))}
                className="w-full accent-brand-600"
              />
            </div>
          ))}
        </div>

        <div className="flex flex-wrap gap-2 pt-2">
          <button onClick={handleSave} className="btn-primary text-xs">
            <Save className="w-3.5 h-3.5" /> Save Weights
          </button>
          <button onClick={() => setDraft({ ...DEFAULTS })} className="btn-secondary text-xs">
            <RotateCcw className="w-3.5 h-3.5" /> Reset Defaults (30/30/15/10/10/5)
          </button>
        </div>
        {savedMsg && <p className="text-xs text-emerald-600">{savedMsg}</p>}
      </div>

      <div className="card p-6 flex items-center justify-between">
        <div>
          <div className="text-sm font-semibold">Color Theme</div>
          <div className="text-xs text-slate-500">Current mode: {theme}</div>
        </div>
        <button onClick={toggleTheme} className="btn-secondary text-xs">
          Switch to {theme === 'dark' ? 'Light' : 'Dark'} Mode
        </button>
      </div>

      <div className="card p-6 flex items-center justify-between gap-4">
        <div>
          <div className="text-sm font-semibold">Gemini External AI Consent</div>
          <div className="text-xs text-slate-500">Opt in before sending sanitized resume text to Google Gemini API.</div>
        </div>
        <label className="inline-flex items-center gap-2 text-xs font-medium cursor-pointer shrink-0">
          <input
            type="checkbox"
            checked={aiConsent}
            onChange={(e) => setAiConsent(e.target.checked)}
            className="rounded border-slate-300 text-brand-600"
          />
          {aiConsent ? 'Enabled' : 'Disabled'}
        </label>
      </div>
    </div>
  )
}
