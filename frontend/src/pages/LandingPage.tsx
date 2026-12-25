import React from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  Brain,
  ChevronDown,
  FileCheck2,
  FileEdit,
  GitCompare,
  Lock,
  MessageSquareCode,
  Moon,
  Sparkles,
  Sun,
  Target,
  Upload,
} from 'lucide-react'
import { useTheme } from '../context/ThemeContext'
import { ResAiLogo } from '../components/Logo'

const FEATURES = [
  {
    icon: Brain,
    title: 'Explainable Match Scoring',
    desc: 'Break down how your resume aligns with a target job description across configurable weighted dimensions backed by real document excerpts.',
  },
  {
    icon: Target,
    title: 'Smart Skill-Gap Analysis',
    desc: 'Distinguishes required vs. preferred skills, handles special names (C++, C#, .NET, Node.js), and flags negated or contradictory mentions.',
  },
  {
    icon: FileEdit,
    title: 'Resume Editor & Builder',
    desc: 'Apply accepted suggestions directly in an editable builder with undo/redo, live A4 preview, ATS-friendly PDF/DOCX exports, and instant re-scoring.',
  },
  {
    icon: Sparkles,
    title: 'Grounded AI Assistant',
    desc: 'Ask questions about your own uploaded resume and target role. Every reply separates confirmed resume evidence from suggested actions.',
  },
  {
    icon: MessageSquareCode,
    title: 'Context-Aware Interview Prep',
    desc: 'Generate role-specific interview questions from your actual resume and evaluate mock answers on relevance and concept coverage.',
  },
  {
    icon: Lock,
    title: 'Privacy-First by Design',
    desc: 'External AI consent is disabled by default, contact details are scrubbed from semantic evidence matching, and accounts support export and permanent deletion.',
  },
]

const STEPS = [
  {
    step: '01',
    icon: Upload,
    title: 'Create an account & upload your resume',
    desc: 'Register in seconds, then upload a PDF, DOCX, or TXT resume alongside any target job description.',
  },
  {
    step: '02',
    icon: Brain,
    title: 'Inspect evidence-backed results',
    desc: 'Review scores calculated strictly from your uploaded document, missing required skills, quality checks, and exact excerpts.',
  },
  {
    step: '03',
    icon: FileEdit,
    title: 'Edit, re-score & prepare',
    desc: 'Apply improvements in the live Resume Editor, export an ATS-friendly PDF/DOCX, and practice targeted interview questions.',
  },
]

export function LandingPage() {
  const { theme, toggleTheme } = useTheme()

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 flex flex-col">
      <header className="border-b border-slate-200 dark:border-slate-800 bg-white/85 dark:bg-slate-900/85 backdrop-blur sticky top-0 z-20">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <ResAiLogo size={34} />
            <div>
              <span className="font-bold text-lg tracking-tight leading-none block">ResAi 2.0</span>
              <span className="text-[10px] text-slate-500 dark:text-slate-400">Resume Intelligence</span>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={toggleTheme}
              className="p-2 rounded-lg text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
              aria-label="Toggle theme"
            >
              {theme === 'dark' ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </button>
            <Link to="/login" className="text-sm font-medium text-slate-700 dark:text-slate-300 hover:text-brand-600">
              Sign in
            </Link>
            <Link to="/register" className="btn-primary py-2 px-4 text-sm">
              Register <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </div>
      </header>

      <main className="flex-1">
        {/* Hero */}
        <section className="max-w-6xl mx-auto px-4 sm:px-6 pt-20 pb-16 text-center">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-brand-50 dark:bg-brand-950/60 text-brand-700 dark:text-brand-300 border border-brand-200 dark:border-brand-800/60 text-xs font-semibold mb-6">
            <FileCheck2 className="w-3.5 h-3.5" /> Analyze Smarter. Improve Faster. Build Your Career.
          </div>
          <h1 className="text-4xl sm:text-5xl lg:text-6xl font-bold tracking-tight text-slate-900 dark:text-white max-w-4xl mx-auto leading-[1.1]">
            Understand how your resume matches any role — using real evidence
          </h1>
          <p className="mt-5 text-base sm:text-lg text-slate-600 dark:text-slate-400 max-w-2xl mx-auto leading-relaxed">
            Evidence-backed semantic matching, skill-gap diagnostics, an ATS-friendly Resume Editor, live job discovery, and grounded mock interview prep. No fabricated scores, sample profiles, or hidden defaults.
          </p>
          <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
            <Link to="/register" className="btn-primary px-6 py-3 text-sm">
              Create Free Account <ArrowRight className="w-4 h-4" />
            </Link>
            <Link to="/login" className="btn-secondary px-6 py-3 text-sm">
              Sign In
            </Link>
            <Link to="/analyze" className="btn-secondary px-6 py-3 text-sm">
              <GitCompare className="w-4 h-4" /> Try Guest Analysis
            </Link>
          </div>
          <p className="mt-4 text-xs text-slate-500 max-w-xl mx-auto">
            All scores are generated only after you upload your own resume and job description. Results are estimated relevance indicators — never employer ATS decisions or hiring probabilities.
          </p>
        </section>

        {/* How it works */}
        <section className="max-w-6xl mx-auto px-4 sm:px-6 pb-16">
          <div className="text-center mb-8">
            <h2 className="text-2xl font-bold tracking-tight">How it works</h2>
            <p className="text-sm text-slate-500 mt-1">Three clear steps from resume upload to targeted application preparation.</p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            {STEPS.map(({ step, icon: Icon, title, desc }) => (
              <div key={step} className="card p-6 space-y-3">
                <div className="flex items-center justify-between">
                  <div className="w-9 h-9 rounded-lg bg-brand-50 dark:bg-brand-950/60 text-brand-600 dark:text-brand-400 flex items-center justify-center">
                    <Icon className="w-4 h-4" />
                  </div>
                  <span className="font-mono text-xs font-bold text-slate-300 dark:text-slate-700">{step}</span>
                </div>
                <h3 className="font-semibold text-base">{title}</h3>
                <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">{desc}</p>
              </div>
            ))}
          </div>
        </section>

        {/* Feature Grid */}
        <section className="max-w-6xl mx-auto px-4 sm:px-6 pb-16">
          <div className="text-center mb-8">
            <h2 className="text-2xl font-bold tracking-tight">Built for real job searches</h2>
            <p className="text-sm text-slate-500 mt-1">Every metric, chart, and suggestion comes from your actual uploaded resume.</p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {FEATURES.map(({ icon: Icon, title, desc }) => (
              <div key={title} className="card p-6">
                <div className="w-10 h-10 rounded-lg bg-brand-50 dark:bg-brand-950/60 text-brand-600 dark:text-brand-400 flex items-center justify-center mb-4">
                  <Icon className="w-5 h-5" />
                </div>
                <h3 className="font-semibold text-base mb-1.5">{title}</h3>
                <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">{desc}</p>
              </div>
            ))}
          </div>
        </section>

        {/* Expandable Technical Details */}
        <section className="max-w-4xl mx-auto px-4 sm:px-6 pb-16">
          <details className="card p-5 group">
            <summary className="cursor-pointer font-semibold text-sm flex items-center justify-between list-none">
              <span>Technical Architecture & Privacy Design</span>
              <ChevronDown className="w-4 h-4 text-slate-400 group-open:rotate-180 transition-transform" />
            </summary>
            <div className="mt-4 pt-4 border-t border-slate-200 dark:border-slate-800 text-xs text-slate-600 dark:text-slate-300 grid grid-cols-1 sm:grid-cols-2 gap-4 leading-relaxed">
              <div>
                <h4 className="font-semibold text-slate-900 dark:text-slate-100 mb-1">Hybrid Matching Engine</h4>
                <p>Uses Sentence-BERT (<code>all-MiniLM-L6-v2</code>) with section-aware chunking, empirical cosine calibration, TF-IDF lexical signals, and configurable scoring weights.</p>
              </div>
              <div>
                <h4 className="font-semibold text-slate-900 dark:text-slate-100 mb-1">Security & Data Ownership</h4>
                <p>JWT authentication with server-side token invalidation, bcrypt password hashing, per-endpoint rate limiting, explicit external AI consent (off by default), JSON data export, and permanent account deletion.</p>
              </div>
            </div>
          </details>
        </section>
      </main>

      <footer className="border-t border-slate-200 dark:border-slate-800 py-6 text-center text-xs text-slate-500">
        ResAi 2.0 — FastAPI · PostgreSQL · React · Tailwind CSS · Sentence-BERT · spaCy · FAISS
      </footer>
    </div>
  )
}
