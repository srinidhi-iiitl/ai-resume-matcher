import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, Briefcase, RotateCcw, Save, SlidersHorizontal, User } from 'lucide-react'
import { useAnalysis } from '../context/AnalysisContext'
import { useTheme } from '../context/ThemeContext'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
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
  const { user, aiConsent, setAiConsent, updateUserLocal } = useAuth()
  const toast = useToast()

  const [draft, setDraft] = useState<Record<string, number>>({ ...customWeights })
  const [targetRole, setTargetRole] = useState(user?.career_preferences?.target_role || '')
  const [experienceLevel, setExperienceLevel] = useState(user?.career_preferences?.experience_level || '')
  const [preferredLocation, setPreferredLocation] = useState(user?.career_preferences?.preferred_location || '')
  const [jobType, setJobType] = useState(user?.career_preferences?.job_type || '')

  useEffect(() => {
    setDraft({ ...customWeights })
  }, [customWeights])

  useEffect(() => {
    setTargetRole(user?.career_preferences?.target_role || '')
    setExperienceLevel(user?.career_preferences?.experience_level || '')
    setPreferredLocation(user?.career_preferences?.preferred_location || '')
    setJobType(user?.career_preferences?.job_type || '')
  }, [user?.id, user?.career_preferences])

  const total = Object.values(draft).reduce((a, b) => a + b, 0)

  const handleSaveWeights = async () => {
    const norm: Record<string, number> = {}
    const denom = total > 0 ? total : 1
    for (const k of Object.keys(draft)) {
      norm[k] = Number((draft[k] / denom).toFixed(4))
    }
    setDraft(norm)
    setCustomWeights(norm)
    if (user) {
      try {
        const res = await api.updateSettings({ preferred_weights: norm })
        updateUserLocal(res.user)
      } catch (err: any) {
        toast.error(err?.message || 'Saved locally, but failed to sync weights to your account.')
        return
      }
    }
    toast.success('Scoring weights normalized and saved.')
  }

  const handleSavePrefs = async () => {
    if (!user) return
    try {
      const res = await api.updateSettings({
        career_preferences: {
          target_role: targetRole.trim() || undefined,
          experience_level: experienceLevel || undefined,
          preferred_location: preferredLocation.trim() || undefined,
          job_type: jobType || undefined,
        },
      })
      updateUserLocal(res.user)
      toast.success('Career preferences updated.')
    } catch (err: any) {
      toast.error(err?.message || 'Could not update career preferences.')
    }
  }

  const handleToggleConsent = async () => {
    const next = !aiConsent
    try {
      await setAiConsent(next)
      toast.success(next ? 'Gemini external AI consent enabled.' : 'Gemini external AI consent revoked.')
    } catch (err: any) {
      toast.error(err?.message || 'Could not update AI consent preference.')
    }
  }

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Settings</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
          Customize scoring weights, appearance, career defaults, and AI consent.
        </p>
      </div>

      {/* Scoring Weights */}
      <section className="card p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-semibold text-sm flex items-center gap-2">
            <SlidersHorizontal className="w-4 h-4 text-brand-600" /> Configurable Scoring Weights
          </h2>
          <span className="text-xs text-slate-500 tabular-nums">
            Sum: {(total * 100).toFixed(0)}% (auto-normalized on save)
          </span>
        </div>

        <div className="space-y-4">
          {WEIGHT_LABELS.map(({ key, label, desc }) => (
            <div key={key} className="space-y-1">
              <div className="flex items-center justify-between text-xs gap-2">
                <div className="min-w-0">
                  <span className="font-semibold">{label}</span>
                  <span className="text-slate-500 ml-2 hidden sm:inline">{desc}</span>
                </div>
                <span className="font-mono font-bold tabular-nums shrink-0">{Math.round((draft[key] ?? 0) * 100)}%</span>
              </div>
              <input
                type="range"
                min={0}
                max={60}
                step={5}
                value={Math.round((draft[key] ?? 0) * 100)}
                onChange={(e) => setDraft((prev) => ({ ...prev, [key]: Number(e.target.value) / 100 }))}
                aria-label={`${label} weight`}
                className="w-full accent-brand-600"
              />
            </div>
          ))}
        </div>

        <div className="flex flex-wrap gap-2 pt-2">
          <button type="button" onClick={handleSaveWeights} className="btn-primary text-xs">
            <Save className="w-3.5 h-3.5" /> Save Weights
          </button>
          <button type="button" onClick={() => setDraft({ ...DEFAULTS })} className="btn-secondary text-xs">
            <RotateCcw className="w-3.5 h-3.5" /> Reset Defaults (30/30/15/10/10/5)
          </button>
        </div>
      </section>

      {/* Career Preferences (signed-in users) */}
      {user && (
        <section className="card p-6 space-y-4">
          <h2 className="font-semibold text-sm flex items-center gap-2">
            <Briefcase className="w-4 h-4 text-brand-600" /> Job Discovery Defaults
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="pref-role" className="label-text">Target Job Role</label>
              <input
                id="pref-role"
                value={targetRole}
                onChange={(e) => setTargetRole(e.target.value)}
                placeholder="e.g., Software Engineer Intern"
                className="input-field"
              />
            </div>
            <div>
              <label htmlFor="pref-exp" className="label-text">Experience Level</label>
              <select
                id="pref-exp"
                value={experienceLevel}
                onChange={(e) => setExperienceLevel(e.target.value)}
                className="input-field"
              >
                <option value="">No preference</option>
                <option value="intern">Student / Intern</option>
                <option value="entry">Entry-Level / Fresher</option>
                <option value="mid">Mid-Level</option>
                <option value="senior">Senior / Lead</option>
              </select>
            </div>
            <div>
              <label htmlFor="pref-loc" className="label-text">Preferred Location</label>
              <input
                id="pref-loc"
                value={preferredLocation}
                onChange={(e) => setPreferredLocation(e.target.value)}
                placeholder="e.g., Bengaluru, India"
                className="input-field"
              />
            </div>
            <div>
              <label htmlFor="pref-type" className="label-text">Opportunity Type</label>
              <select
                id="pref-type"
                value={jobType}
                onChange={(e) => setJobType(e.target.value)}
                className="input-field"
              >
                <option value="">No preference</option>
                <option value="INTERN">Internship</option>
                <option value="FULLTIME">Full-time</option>
                <option value="PARTTIME">Part-time</option>
                <option value="CONTRACTOR">Contract</option>
              </select>
            </div>
          </div>
          <div className="flex justify-end">
            <button type="button" onClick={handleSavePrefs} className="btn-secondary text-xs">
              <Save className="w-3.5 h-3.5" /> Save Career Defaults
            </button>
          </div>
        </section>
      )}

      {/* Appearance */}
      <section className="card p-6 flex items-center justify-between gap-4">
        <div>
          <div className="text-sm font-semibold">Color Theme</div>
          <div className="text-xs text-slate-500">Current mode: {theme}</div>
        </div>
        <button type="button" onClick={toggleTheme} className="btn-secondary text-xs">
          Switch to {theme === 'dark' ? 'Light' : 'Dark'} Mode
        </button>
      </section>

      {/* External AI Consent */}
      <section className="card p-6 flex items-center justify-between gap-4">
        <div>
          <div className="text-sm font-semibold">Gemini External AI Consent</div>
          <div className="text-xs text-slate-500">
            Opt in before sending sanitized resume excerpts to Google Gemini API.
          </div>
        </div>
        <button
          type="button"
          role="switch"
          aria-checked={aiConsent}
          aria-label="Toggle Gemini external AI consent"
          onClick={handleToggleConsent}
          className={`relative inline-flex h-6 w-11 shrink-0 items-center rounded-full transition-colors focus:outline-none focus:ring-2 focus:ring-brand-500 focus:ring-offset-2 ${
            aiConsent ? 'bg-brand-600' : 'bg-slate-300 dark:bg-slate-600'
          }`}
        >
          <span
            className={`inline-block h-4 w-4 transform rounded-full bg-white shadow transition-transform ${
              aiConsent ? 'translate-x-6' : 'translate-x-1'
            }`}
          />
        </button>
      </section>

      {/* Account shortcut */}
      <section className="card p-5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-slate-100 dark:bg-slate-800 flex items-center justify-center">
            <User className="w-4 h-4 text-slate-600 dark:text-slate-300" />
          </div>
          <div>
            <div className="text-sm font-semibold">Profile, Password & Data Rights</div>
            <div className="text-xs text-slate-500">
              {user
                ? 'Edit your display name, change password, export data, or delete your account.'
                : 'Sign in or create an account to save history and manage personal data.'}
            </div>
          </div>
        </div>
        <Link to={user ? '/profile' : '/login'} className="btn-secondary text-xs py-1.5 px-3">
          {user ? 'Open Profile & Privacy' : 'Sign In'} <ArrowRight className="w-3.5 h-3.5" />
        </Link>
      </section>
    </div>
  )
}
