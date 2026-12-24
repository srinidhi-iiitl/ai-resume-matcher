import React, { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  Brain,
  ChevronDown,
  Compass,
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
    desc: 'See exactly why your resume earned its score across 6 weighted dimensions, backed by real excerpts from your resume and job description.',
  },
  {
    icon: Target,
    title: 'Smart Skill-Gap Analysis',
    desc: 'Separates required vs. preferred skills, handles special names (C++, C#, .NET, Node.js), and flags negated or contradictory mentions.',
  },
  {
    icon: FileEdit,
    title: 'Resume Editor & Builder',
    desc: 'Apply accepted rewrites directly in an editable builder with undo/redo, live A4 preview, ATS PDF/DOCX exports, and instant re-scoring.',
  },
  {
    icon: Sparkles,
    title: 'Grounded AI Assistant',
    desc: 'Chat about your score, skill gaps, and project bullets. Every reply separates confirmed resume evidence from suggested actions.',
  },
  {
    icon: MessageSquareCode,
    title: 'Context-Aware Interview Prep',
    desc: 'Generates role-specific questions and evaluates mock answers on topic relevance, reference match, and concept coverage.',
  },
  {
    icon: Lock,
    title: 'Privacy-First by Design',
    desc: 'Instant guest mode, contact/PII scrubbed from evidence matching, consent-gated external AI, and permanent account data deletion.',
  },
]

const STEPS = [
  {
    step: '01',
    icon: Upload,
    title: 'Upload your resume & job post',
    desc: 'Drop a PDF, DOCX, or TXT file (or paste text) alongside any target job description.',
  },
  {
    step: '02',
    icon: Brain,
    title: 'Inspect evidence-backed gaps',
    desc: 'Review calibrated match scores, missing required skills, quality findings, and exact resume excerpts.',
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
  const [skillWeight, setSkillWeight] = useState(30)
  const [semWeight, setSemWeight] = useState(30)
  const remaining = Math.max(0, 100 - skillWeight - semWeight)
  // Illustrative static example inputs (explicitly labeled as interactive demo!)
  const demoScore = ((semWeight * 78 + skillWeight * 70 + remaining * 68) / 100).toFixed(1)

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
              onClick={toggleTheme}
              className="p-2 rounded-lg text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
              aria-label="Toggle theme"
            >
              {theme === 'dark' ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </button>
            <Link to="/profile" className="text-sm font-medium text-slate-600 dark:text-slate-300 hover:text-brand-600">
              Sign in
            </Link>
            <Link to="/analyze" className="btn-primary py-2 px-4 text-sm">
              Launch App <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </div>
      </header>

      <main className="flex-1">
        {/* Hero */}
        <section className="max-w-6xl mx-auto px-4 sm:px-6 pt-16 pb-14 text-center">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-brand-50 dark:bg-brand-600/15 text-brand-700 dark:text-brand-300 border border-brand-200 dark:border-brand-700/40 text-xs font-semibold mb-6">
            <FileCheck2 className="w-3.5 h-3.5" /> Analyze Smarter. Improve Faster. Build Your Career.
          </div>
          <h1 className="text-4xl sm:text-5xl lg:text-6xl font-bold tracking-tight text-slate-900 dark:text-white max-w-4xl mx-auto leading-[1.1]">
            Understand how your resume matches any role — and improve it in minutes
          </h1>
          <p className="mt-5 text-base sm:text-lg text-slate-600 dark:text-slate-400 max-w-2xl mx-auto leading-relaxed">
            Evidence-backed matching, honest skill-gap diagnostics, an ATS-friendly Resume Editor, and grounded mock interview prep — all running privately with zero required sign-up.
          </p>
          <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
            <Link to="/analyze" className="btn-primary px-6 py-3 text-sm">
              Analyze a Resume <ArrowRight className="w-4 h-4" />
            </Link>
            <Link to="/editor" className="btn-secondary px-6 py-3 text-sm">
              <FileEdit className="w-4 h-4" /> Open Resume Editor
            </Link>
            <Link to="/career" className="btn-secondary px-6 py-3 text-sm">
              <GitCompare className="w-4 h-4" /> Rank Multiple JDs
            </Link>
          </div>
          <p className="mt-4 text-xs text-slate-500">
            Guest mode works instantly. Scores are estimated relevance indicators — never employer ATS decisions or hiring probabilities.
          </p>
        </section>

        {/* Interactive Scoring Demo Preview */}
        <section className="max-w-5xl mx-auto px-4 sm:px-6 pb-16">
          <div className="card p-6 sm:p-8 grid grid-cols-1 md:grid-cols-2 gap-8 items-center">
            <div className="space-y-4">
              <span className="text-[11px] font-bold uppercase tracking-wider text-brand-600">Interactive Scoring Preview</span>
              <h2 className="text-xl font-bold tracking-tight">Adjust scoring weights transparently</h2>
              <p className="text-sm text-slate-600 dark:text-slate-400">
                Every score in ResAi 2.0 is built from configurable weights. Try adjusting how much you prioritize semantic fit vs. exact technical skills on this illustrative example.
              </p>
              <div className="space-y-3 text-xs pt-1">
                <div>
                  <div className="flex justify-between mb-1">
                    <span className="font-medium">Semantic Similarity Weight</span>
                    <span className="font-mono font-bold">{semWeight}%</span>
                  </div>
                  <input
                    type="range"
                    min={10}
                    max={50}
                    step={5}
                    value={semWeight}
                    onChange={(e) => setSemWeight(Number(e.target.value))}
                    className="w-full accent-brand-600"
                    aria-label="Demo semantic similarity weight"
                  />
                </div>
                <div>
                  <div className="flex justify-between mb-1">
                    <span className="font-medium">Technical Skills Weight</span>
                    <span className="font-mono font-bold">{skillWeight}%</span>
                  </div>
                  <input
                    type="range"
                    min={10}
                    max={50}
                    step={5}
                    value={skillWeight}
                    onChange={(e) => setSkillWeight(Number(e.target.value))}
                    className="w-full accent-brand-600"
                    aria-label="Demo technical skills weight"
                  />
                </div>
                <p className="text-[11px] text-slate-400">
                  Remaining {remaining}% allocated to Experience, Projects, Keywords & Structure.
                </p>
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 p-6 space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <div className="text-[11px] uppercase font-semibold text-slate-400">Illustrative Example</div>
                  <div className="text-3xl font-bold text-brand-600 tabular-nums mt-0.5">{demoScore}%</div>
                </div>
                <Link to="/analyze" className="btn-primary text-xs py-2 px-3.5">
                  Try with yours →
                </Link>
              </div>
              <div className="space-y-2.5 text-xs">
                {[
                  { label: 'Semantic Alignment (cal.)', val: 78, w: semWeight },
                  { label: 'Technical Skill Coverage', val: 70, w: skillWeight },
                  { label: 'Experience, Projects & Structure', val: 68, w: remaining },
                ].map((row) => (
                  <div key={row.label} className="space-y-1">
                    <div className="flex justify-between text-[11px]">
                      <span className="text-slate-600 dark:text-slate-300">{row.label}</span>
                      <span className="font-mono text-slate-500">{row.val}% × {row.w}%</span>
                    </div>
                    <div className="h-2 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
                      <div className="h-full rounded-full bg-brand-600 transition-all" style={{ width: `${row.val}%` }} />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </section>

        {/* How it works */}
        <section className="max-w-6xl mx-auto px-4 sm:px-6 pb-16">
          <div className="text-center mb-8">
            <h2 className="text-2xl font-bold tracking-tight">How it works</h2>
            <p className="text-sm text-slate-500 mt-1">Three focused steps from resume draft to confident application.</p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            {STEPS.map(({ step, icon: Icon, title, desc }) => (
              <div key={step} className="card p-6 space-y-3">
                <div className="flex items-center justify-between">
                  <div className="w-9 h-9 rounded-lg bg-brand-50 dark:bg-brand-600/15 text-brand-600 dark:text-brand-400 flex items-center justify-center">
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
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {FEATURES.map(({ icon: Icon, title, desc }) => (
              <div key={title} className="card p-6">
                <div className="w-10 h-10 rounded-lg bg-brand-50 dark:bg-brand-600/15 text-brand-600 dark:text-brand-400 flex items-center justify-center mb-4">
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
              <span>Technical Architecture & NLP Model Details (for reviewers & engineers)</span>
              <ChevronDown className="w-4 h-4 text-slate-400 group-open:rotate-180 transition-transform" />
            </summary>
            <div className="mt-4 pt-4 border-t border-slate-200 dark:border-slate-800 text-xs text-slate-600 dark:text-slate-300 grid grid-cols-1 sm:grid-cols-2 gap-4 leading-relaxed">
              <div>
                <h4 className="font-semibold text-slate-900 dark:text-slate-100 mb-1">Hybrid Matching Pipeline</h4>
                <p>Uses Sentence-BERT (<code>all-MiniLM-L6-v2</code>) with SHA-256 LRU caching, paragraph-aware chunking, empirical cosine calibration [0.14, 0.87], TF-IDF n-gram lexical matching, and optional Cross-Encoder reranking.</p>
              </div>
              <div>
                <h4 className="font-semibold text-slate-900 dark:text-slate-100 mb-1">Safety & Engineering</h4>
                <p>FastAPI + Pydantic v2, SQLAlchemy + Alembic (PostgreSQL / SQLite), JWT + bcrypt, magic-byte file verification, PII scrubbing before evidence matching, prompt-injection neutralization, and deterministic non-LLM fallbacks.</p>
              </div>
            </div>
          </details>
        </section>

        <section className="border-t border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
          <div className="max-w-6xl mx-auto px-4 sm:px-6 py-10 grid grid-cols-2 md:grid-cols-4 gap-6 text-center">
            <div>
              <div className="text-2xl font-bold text-brand-600">6 Factors</div>
              <div className="text-xs text-slate-500 mt-1">Configurable Scoring Weights</div>
            </div>
            <div>
              <div className="text-2xl font-bold text-brand-600">163 Skills</div>
              <div className="text-xs text-slate-500 mt-1">566 Aliases · 17 Domains</div>
            </div>
            <div>
              <div className="text-2xl font-bold text-brand-600">10 Roles</div>
              <div className="text-xs text-slate-500 mt-1">Career Compatibility Profiles</div>
            </div>
            <div>
              <div className="text-2xl font-bold text-brand-600">Local-First</div>
              <div className="text-xs text-slate-500 mt-1">Full Fallback Without API Keys</div>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-slate-200 dark:border-slate-800 py-6 text-center text-xs text-slate-500">
        ResAi 2.0 — Built with FastAPI · React · Tailwind CSS · Sentence-BERT · spaCy · FAISS · SQLAlchemy
      </footer>
    </div>
  )
}
