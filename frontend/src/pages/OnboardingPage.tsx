import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  ArrowRight,
  Bot,
  Briefcase,
  Compass,
  FileCheck2,
  FileEdit,
  FileText,
  Loader2,
  MessageSquareCode,
  Moon,
  ShieldCheck,
  Sparkles,
  Sun,
  Target,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'
import { useToast } from '../context/ToastContext'
import { ResAiLogo } from '../components/Logo'

const FEATURE_HIGHLIGHTS = [
  { icon: FileCheck2, label: 'Resume analysis & ATS-style scoring' },
  { icon: Sparkles, label: 'Semantic resume-to-job matching' },
  { icon: Target, label: 'Skill-gap analysis & priorities' },
  { icon: FileEdit, label: 'Resume optimizer & live editor' },
  { icon: Briefcase, label: 'Live job & internship discovery' },
  { icon: Bot, label: 'Evidence-grounded AI assistant' },
  { icon: MessageSquareCode, label: 'Mock interview preparation' },
  { icon: FileText, label: 'Tailored cover letter generator' },
  { icon: Compass, label: 'Career role recommendations' },
]

export function OnboardingPage() {
  const { user, completeOnboarding } = useAuth()
  const { theme, toggleTheme } = useTheme()
  const toast = useToast()
  const navigate = useNavigate()

  const firstName = user?.full_name?.trim().split(/\s+/)[0] || 'there'

  const [targetRole, setTargetRole] = useState(user?.career_preferences?.target_role || '')
  const [experienceLevel, setExperienceLevel] = useState(user?.career_preferences?.experience_level || '')
  const [preferredLocation, setPreferredLocation] = useState(user?.career_preferences?.preferred_location || '')
  const [jobType, setJobType] = useState(user?.career_preferences?.job_type || '')
  // External AI consent is ALWAYS optional and disabled by default
  const [aiConsentDraft, setAiConsentDraft] = useState<boolean>(false)
  const [submitting, setSubmitting] = useState<'save' | 'skip' | null>(null)
  const [error, setError] = useState<string | null>(null)

  const handleFinish = async (skip: boolean) => {
    setError(null)
    setSubmitting(skip ? 'skip' : 'save')
    try {
      await completeOnboarding({
        completed: true,
        skipped: skip,
        career_preferences: skip
          ? undefined
          : {
              target_role: targetRole.trim() || undefined,
              experience_level: experienceLevel || undefined,
              preferred_location: preferredLocation.trim() || undefined,
              job_type: jobType || undefined,
            },
        ai_consent: skip ? false : aiConsentDraft,
      })
      toast.success(
        skip
          ? 'Onboarding skipped. You can update preferences anytime in Settings.'
          : 'You are all set! Upload your first resume to begin.',
      )
      navigate('/dashboard', { replace: true })
    } catch (err: any) {
      setError(err?.message || 'Could not save your preferences. Please try again.')
    } finally {
      setSubmitting(null)
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 flex flex-col">
      <header className="h-16 px-4 sm:px-6 flex items-center justify-between max-w-5xl w-full mx-auto">
        <div className="flex items-center gap-2.5">
          <ResAiLogo size={32} />
          <div>
            <span className="font-bold text-base tracking-tight leading-none block">ResAi 2.0</span>
            <span className="text-[10px] text-slate-500 dark:text-slate-400">Workspace Setup</span>
          </div>
        </div>
        <button
          type="button"
          onClick={toggleTheme}
          aria-label="Toggle color theme"
          className="p-2 rounded-lg text-slate-600 dark:text-slate-300 hover:bg-slate-200/70 dark:hover:bg-slate-800 transition-colors"
        >
          {theme === 'dark' ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
        </button>
      </header>

      <main className="flex-1 flex items-start sm:items-center justify-center px-4 py-6 sm:py-10">
        <div className="w-full max-w-3xl space-y-6">
          {/* Welcome header */}
          <div className="text-center space-y-2.5">
            <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-brand-50 dark:bg-brand-600/15 text-brand-700 dark:text-brand-300 border border-brand-200 dark:border-brand-700/40 text-xs font-semibold">
              Quick Setup · Optional
            </div>
            <h1 className="text-3xl sm:text-4xl font-bold tracking-tight text-slate-900 dark:text-white">
              Welcome, {firstName}!
            </h1>
            <p className="text-sm sm:text-base text-slate-600 dark:text-slate-400 max-w-xl mx-auto">
              ResAi analyzes how well your resume fits target roles using explainable semantic matching, highlights skill gaps, and helps you prepare with confidence.
            </p>
          </div>

          {/* What's included */}
          <div className="card p-5 sm:p-6">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-3">
              Included in your workspace
            </h2>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
              {FEATURE_HIGHLIGHTS.map(({ icon: Icon, label }) => (
                <div
                  key={label}
                  className="flex items-center gap-2.5 rounded-lg bg-slate-50 dark:bg-slate-800/50 px-3 py-2 text-xs font-medium text-slate-700 dark:text-slate-300"
                >
                  <Icon className="w-3.5 h-3.5 text-brand-600 dark:text-brand-400 shrink-0" />
                  <span>{label}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Optional preferences card */}
          <div className="card p-5 sm:p-6 space-y-5">
            <div>
              <h2 className="text-base font-semibold">Tailor your job discovery defaults <span className="text-xs font-normal text-slate-400">(optional)</span></h2>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                Used to pre-fill filters in Job Discovery. You can skip this or change it anytime.
              </p>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label htmlFor="onb-role" className="label-text">Target Job Role</label>
                <input
                  id="onb-role"
                  type="text"
                  value={targetRole}
                  onChange={(e) => setTargetRole(e.target.value)}
                  placeholder="e.g., Software Engineer Intern"
                  className="input-field"
                />
              </div>

              <div>
                <label htmlFor="onb-level" className="label-text">Experience Level</label>
                <select
                  id="onb-level"
                  value={experienceLevel}
                  onChange={(e) => setExperienceLevel(e.target.value)}
                  className="input-field"
                >
                  <option value="">No preference</option>
                  <option value="intern">Student / Intern</option>
                  <option value="entry">Entry-Level / Fresher</option>
                  <option value="mid">Mid-Level (2–5 years)</option>
                  <option value="senior">Senior / Lead (5+ years)</option>
                </select>
              </div>

              <div>
                <label htmlFor="onb-location" className="label-text">Preferred Job Location</label>
                <input
                  id="onb-location"
                  type="text"
                  value={preferredLocation}
                  onChange={(e) => setPreferredLocation(e.target.value)}
                  placeholder="e.g., Bengaluru, India or Remote"
                  className="input-field"
                />
              </div>

              <div>
                <label htmlFor="onb-type" className="label-text">Opportunity Type</label>
                <select
                  id="onb-type"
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

            {/* Optional AI consent (disabled by default) */}
            <div className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50/70 dark:bg-slate-800/40 p-4 flex items-start justify-between gap-4">
              <div className="space-y-1">
                <div className="flex items-center gap-1.5 text-sm font-semibold">
                  <ShieldCheck className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
                  Optional External AI Assistance (Gemini)
                </div>
                <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
                  Off by default. Enable only if you want sanitized resume excerpts sent to Google Gemini for richer rewrites, chat, and cover letters. ResAi works fully with local models even if you leave this off.
                </p>
              </div>
              <button
                type="button"
                role="switch"
                aria-checked={aiConsentDraft}
                aria-label="Enable optional Gemini external AI consent"
                onClick={() => setAiConsentDraft((v) => !v)}
                className={`relative inline-flex h-6 w-11 shrink-0 items-center rounded-full transition-colors focus:outline-none focus:ring-2 focus:ring-brand-500 focus:ring-offset-2 ${
                  aiConsentDraft ? 'bg-brand-600' : 'bg-slate-300 dark:bg-slate-600'
                }`}
              >
                <span
                  className={`inline-block h-4 w-4 transform rounded-full bg-white shadow transition-transform ${
                    aiConsentDraft ? 'translate-x-6' : 'translate-x-1'
                  }`}
                />
              </button>
            </div>

            {error && (
              <div role="alert" className="rounded-lg border border-rose-200 dark:border-rose-800 bg-rose-50 dark:bg-rose-950/30 px-3.5 py-2.5 text-xs text-rose-700 dark:text-rose-300">
                {error}
              </div>
            )}

            <div className="flex flex-col-reverse sm:flex-row sm:items-center sm:justify-between gap-3 pt-1">
              <button
                type="button"
                onClick={() => handleFinish(true)}
                disabled={submitting !== null}
                className="btn-secondary py-2.5 px-5 text-sm"
              >
                {submitting === 'skip' && <Loader2 className="w-4 h-4 animate-spin" />}
                Skip for now
              </button>
              <button
                type="button"
                onClick={() => handleFinish(false)}
                disabled={submitting !== null}
                className="btn-primary py-2.5 px-6 text-sm"
              >
                {submitting === 'save' ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" /> Saving...
                  </>
                ) : (
                  <>
                    Get Started <ArrowRight className="w-4 h-4" />
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      </main>
    </div>
  )
}
