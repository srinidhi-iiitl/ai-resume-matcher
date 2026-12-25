import React, { useEffect, useRef, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Download,
  FileUp,
  Info,
  Loader2,
  Sparkles,
  Target,
  Upload,
} from 'lucide-react'
import { api } from '../lib/api'
import { useAnalysis } from '../context/AnalysisContext'
import { ScoreRing } from '../components/ScoreRing'
import { SkillBadge } from '../components/SkillBadge'

const SAMPLE_RESUME = `Aarav Sharma
aarav.sharma@example.com | +91-9876543210 | Bengaluru, India
https://github.com/aaravsharma | https://linkedin.com/in/aaravsharma

PROFESSIONAL SUMMARY
Software engineering graduate focused on backend APIs, Python, and applied NLP systems.

TECHNICAL SKILLS
Python, JavaScript, TypeScript, React, FastAPI, Flask, SQL, PostgreSQL, Docker, Git, Scikit-learn, spaCy, Machine Learning, REST API, pytest, Node.js, C++

EXPERIENCE
Software Engineering Intern | Acme Analytics | Jan 2025 - Jun 2025
- Built REST API endpoints in FastAPI and PostgreSQL serving 12,000+ daily requests.
- Worked on backend optimization and reduced p95 query latency by 34% via composite indexing.
- Automated pytest integration test suites in GitHub Actions CI/CD pipelines.

PROJECTS
ResAi Matcher
- Developed an NLP resume matcher using Python, TF-IDF, cosine similarity, and pdfplumber.
- Containerized the service with Docker and implemented structured error handling.

EDUCATION
B.Tech in Computer Science and Engineering | 2021 - 2025 | CGPA: 8.6/10`

const SAMPLE_JD = `Backend / AI Software Engineer (Entry-Mid Level)
We are looking for a Software Engineer with 1-3 years of experience to build scalable APIs and ML-powered search features.

Responsibilities:
- Design and maintain production REST APIs using Python, FastAPI, and PostgreSQL.
- Implement semantic search and NLP pipelines using embeddings, Scikit-learn, and vector databases.
- Containerize services with Docker and collaborate via Git and CI/CD pipelines.
- Write reliable unit and integration tests using pytest.

Required Qualifications:
- Strong proficiency in Python, SQL, PostgreSQL, and REST API design.
- Hands-on experience with Docker, Git, and automated testing (pytest).
- Familiarity with Machine Learning, NLP, and FastAPI or Django.
- B.Tech / B.S. in Computer Science or related field.

Preferred / Nice to Have:
- Experience with Kubernetes, AWS, Redis, and Sentence Transformers / RAG.
- Familiarity with React or TypeScript.`

export function AnalyzePage() {
  const { currentAnalysis, setCurrentAnalysis, setLastJdText, customWeights } = useAnalysis()
  const location = useLocation()
  const [inputMode, setInputMode] = useState<'file' | 'text'>('file')
  const [file, setFile] = useState<File | null>(null)
  const [dragging, setDragging] = useState(false)
  const [resumeText, setResumeText] = useState('')
  const [jdText, setJdText] = useState('')
  const [jobTitle, setJobTitle] = useState('')
  const [company, setCompany] = useState('')

  useEffect(() => {
    const st = location.state as {
      prefillJd?: string
      prefillTitle?: string
      prefillCompany?: string
      prefillFile?: File
    } | null
    if (st?.prefillJd) {
      setJdText(st.prefillJd)
      if (st.prefillTitle) setJobTitle(st.prefillTitle)
      if (st.prefillCompany) setCompany(st.prefillCompany)
    }
    if (st?.prefillFile) {
      setInputMode('file')
      setFile(st.prefillFile)
      setResumeLabel(st.prefillFile.name.replace(/\.(pdf|docx|txt)$/i, ''))
    }
  }, [location.state])
  const [resumeLabel, setResumeLabel] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [openDim, setOpenDim] = useState<string | null>('semantic_similarity')
  const [downloadingPdf, setDownloadingPdf] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setDragging(false)
    const f = e.dataTransfer.files?.[0]
    if (f) {
      setFile(f)
      if (!resumeLabel) setResumeLabel(f.name.replace(/\.(pdf|docx|txt)$/i, ''))
    }
  }

  const loadSample = () => {
    setInputMode('text')
    setResumeText(SAMPLE_RESUME)
    setJdText(SAMPLE_JD)
    setJobTitle('Backend / AI Software Engineer')
    setCompany('Example Tech')
    setResumeLabel('Sample Resume v1')
    setError(null)
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)

    if (!jdText.trim() || jdText.trim().length < 20) {
      setError('Please paste a job description of at least 20 characters.')
      return
    }
    if (inputMode === 'file' && !file) {
      setError('Please select or drag-and-drop a PDF, DOCX, or TXT resume.')
      return
    }
    if (inputMode === 'text' && resumeText.trim().length < 20) {
      setError('Please paste at least 20 characters of resume text.')
      return
    }

    setLoading(true)
    try {
      let res
      if (inputMode === 'file' && file) {
        const fd = new FormData()
        fd.append('resume', file)
        fd.append('job_description', jdText)
        fd.append('job_title', jobTitle || 'Target Role')
        fd.append('company', company)
        fd.append('resume_label', resumeLabel || file.name)
        fd.append('custom_weights', JSON.stringify(customWeights))
        res = await api.analyzeFile(fd)
      } else {
        res = await api.analyzeText({
          resume_text: resumeText,
          job_description: jdText,
          job_title: jobTitle || 'Target Role',
          company,
          resume_label: resumeLabel || 'Pasted Resume',
          custom_weights: customWeights,
        })
      }
      setCurrentAnalysis(res)
      setLastJdText(jdText)
    } catch (err: any) {
      setError(err.message || 'Analysis failed. Please verify your inputs and try again.')
    } finally {
      setLoading(false)
    }
  }

  const handlePdf = async () => {
    if (!currentAnalysis?.analysis_id) return
    setDownloadingPdf(true)
    try {
      await api.downloadPdfReport(currentAnalysis.analysis_id)
    } catch (err: any) {
      setError(err.message || 'PDF export failed.')
    } finally {
      setDownloadingPdf(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Analyze Resume</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Upload a PDF, DOCX, or TXT resume (or paste text) to run explainable hybrid matching and quality diagnostics.
          </p>
        </div>
        <button type="button" onClick={loadSample} className="btn-secondary text-xs py-1.5 px-3">
          Load Sample Resume & JD
        </button>
      </div>

      <form onSubmit={handleSubmit} className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="card p-5 space-y-4">
          <div className="flex items-center justify-between">
            <span className="label-text mb-0">Resume Source</span>
            <div className="inline-flex rounded-lg border border-slate-200 dark:border-slate-700 p-0.5 text-xs">
              <button
                type="button"
                onClick={() => setInputMode('file')}
                className={`px-3 py-1 rounded-md font-medium transition ${
                  inputMode === 'file' ? 'bg-brand-600 text-white' : 'text-slate-600 dark:text-slate-400'
                }`}
              >
                Upload File
              </button>
              <button
                type="button"
                onClick={() => setInputMode('text')}
                className={`px-3 py-1 rounded-md font-medium transition ${
                  inputMode === 'text' ? 'bg-brand-600 text-white' : 'text-slate-600 dark:text-slate-400'
                }`}
              >
                Paste Text
              </button>
            </div>
          </div>

          {inputMode === 'file' ? (
            <div
              onDragOver={(e) => {
                e.preventDefault()
                setDragging(true)
              }}
              onDragLeave={() => setDragging(false)}
              onDrop={handleDrop}
              onClick={() => fileInputRef.current?.click()}
              className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-colors ${
                dragging
                  ? 'border-brand-500 bg-brand-50/70 dark:bg-brand-950/30'
                  : 'border-slate-300 dark:border-slate-700 hover:border-brand-400 hover:bg-slate-50 dark:hover:bg-slate-800/40'
              }`}
              role="button"
              tabIndex={0}
              aria-label="Upload resume file"
            >
              <input
                ref={fileInputRef}
                type="file"
                accept=".pdf,.docx,.txt"
                className="hidden"
                onChange={(e) => {
                  const f = e.target.files?.[0] || null
                  setFile(f)
                  if (f && !resumeLabel) setResumeLabel(f.name.replace(/\.(pdf|docx|txt)$/i, ''))
                }}
              />
              {file ? (
                <div className="flex flex-col items-center gap-1.5">
                  <FileUp className="w-8 h-8 text-emerald-500" />
                  <p className="text-sm font-semibold">{file.name}</p>
                  <p className="text-xs text-slate-500">{(file.size / 1024).toFixed(1)} KB · Click to replace</p>
                </div>
              ) : (
                <div className="flex flex-col items-center gap-2">
                  <Upload className="w-8 h-8 text-slate-400" />
                  <p className="text-sm font-medium">Drag & drop your resume here, or click to browse</p>
                  <p className="text-xs text-slate-500">Supports PDF, DOCX, TXT (max 10 MB, magic-byte validated)</p>
                </div>
              )}
            </div>
          ) : (
            <textarea
              value={resumeText}
              onChange={(e) => setResumeText(e.target.value)}
              rows={9}
              placeholder="Paste your resume text here..."
              className="input-field font-mono text-xs"
            />
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="label-text" htmlFor="resume-label">Version Label</label>
              <input
                id="resume-label"
                value={resumeLabel}
                onChange={(e) => setResumeLabel(e.target.value)}
                placeholder="e.g., Backend Resume v2"
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text" htmlFor="company">Company (Optional)</label>
              <input
                id="company"
                value={company}
                onChange={(e) => setCompany(e.target.value)}
                placeholder="e.g., Stripe"
                className="input-field"
              />
            </div>
          </div>
        </div>

        <div className="card p-5 space-y-4 flex flex-col">
          <div>
            <label className="label-text" htmlFor="job-title">Target Job Title</label>
            <input
              id="job-title"
              value={jobTitle}
              onChange={(e) => setJobTitle(e.target.value)}
              placeholder="e.g., AI / ML Engineer"
              className="input-field"
            />
          </div>
          <div className="flex-1 flex flex-col">
            <label className="label-text" htmlFor="jd-text">Job Description</label>
            <textarea
              id="jd-text"
              value={jdText}
              onChange={(e) => setJdText(e.target.value)}
              rows={9}
              placeholder="Paste the full job description (requirements, preferred skills, responsibilities)..."
              className="input-field flex-1"
            />
          </div>

          {error && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 dark:bg-rose-950/30 dark:border-rose-800 px-3.5 py-2.5 text-xs text-rose-700 dark:text-rose-300 flex items-start gap-2">
              <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          <button type="submit" disabled={loading} className="btn-primary w-full py-3">
            {loading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" /> Running Hybrid NLP Analysis...
              </>
            ) : (
              <>Run Full Analysis</>
            )}
          </button>
        </div>
      </form>

      {/* Results */}
      {currentAnalysis && (
        <div className="space-y-5 pt-2">
          {/* Disclaimer */}
          <div className="rounded-xl border border-brand-200 dark:border-brand-800/60 bg-brand-50/60 dark:bg-brand-950/20 px-4 py-3 text-xs text-slate-700 dark:text-slate-300 flex items-start gap-2.5">
            <Info className="w-4 h-4 text-brand-600 shrink-0 mt-0.5" />
            <span>{currentAnalysis.match.disclaimer}</span>
          </div>

          {/* Warnings from parser */}
          {currentAnalysis.parsed_resume.warnings?.length > 0 && (
            <div className="rounded-xl border border-amber-200 dark:border-amber-800/60 bg-amber-50 dark:bg-amber-950/20 px-4 py-3 text-xs text-amber-800 dark:text-amber-300 space-y-1">
              {currentAnalysis.parsed_resume.warnings.map((w, i) => (
                <div key={i} className="flex items-start gap-2">
                  <AlertTriangle className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                  <span>{w}</span>
                </div>
              ))}
            </div>
          )}

          {/* Hero summary */}
          <div className="card p-6 grid grid-cols-1 md:grid-cols-3 gap-6 items-center">
            <div className="flex flex-col items-center">
              <ScoreRing
                score={currentAnalysis.match.overall_score}
                label={currentAnalysis.match.match_tier}
                sublabel="Estimated Match"
              />
            </div>

            <div className="md:col-span-2 space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h2 className="text-xl font-bold">{currentAnalysis.job_title}</h2>
                  <p className="text-xs text-slate-500 mt-1">
                    {currentAnalysis.match.jd_analysis.plain_language_summary}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  {currentAnalysis.analysis_id && (
                    <button
                      onClick={handlePdf}
                      disabled={downloadingPdf}
                      className="btn-secondary text-xs py-1.5 px-3"
                    >
                      {downloadingPdf ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Download className="w-3.5 h-3.5" />}
                      Download PDF
                    </button>
                  )}
                  <Link to="/optimizer" className="btn-primary text-xs py-1.5 px-3">
                    <Sparkles className="w-3.5 h-3.5" /> AI Optimizer
                  </Link>
                </div>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60">
                  <div className="text-slate-500">Required Skills</div>
                  <div className="text-lg font-bold text-emerald-600 mt-0.5">
                    {currentAnalysis.match.coverage.required_skill_coverage !== null
                      ? `${currentAnalysis.match.coverage.required_skill_coverage}%`
                      : 'N/A'}
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60">
                  <div className="text-slate-500">Preferred Skills</div>
                  <div className="text-lg font-bold text-amber-600 mt-0.5">
                    {currentAnalysis.match.coverage.preferred_skill_coverage !== null
                      ? `${currentAnalysis.match.coverage.preferred_skill_coverage}%`
                      : 'N/A'}
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60">
                  <div className="text-slate-500">Quality Score</div>
                  <div className="text-lg font-bold text-brand-600 mt-0.5">
                    {currentAnalysis.quality.quality_score}/100
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60">
                  <div className="text-slate-500">Sections Parsed</div>
                  <div className="text-lg font-bold mt-0.5">
                    {currentAnalysis.parsed_resume.sections_present.length}
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Explainable Score Breakdown */}
          <div className="card p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="font-semibold text-base">Explainable Score Breakdown</h3>
              <details className="text-xs text-slate-500">
                <summary className="cursor-pointer hover:text-brand-600 select-none">Technical details</summary>
                <span className="block mt-1 font-mono text-[11px]">Backend: {currentAnalysis.match.embedding_backend}</span>
              </details>
            </div>
            <div className="divide-y divide-slate-200 dark:divide-slate-800">
              {Object.entries(currentAnalysis.match.breakdown).map(([key, comp]) => {
                const isOpen = openDim === key
                return (
                  <div key={key} className="py-3">
                    <button
                      type="button"
                      onClick={() => setOpenDim(isOpen ? null : key)}
                      className="w-full flex items-center gap-4 text-left"
                    >
                      <div className="w-44 shrink-0">
                        <div className="text-sm font-medium">{comp.label}</div>
                        <div className="text-[11px] text-slate-500">
                          Weight: {comp.effective_weight}% {comp.configured_weight !== comp.effective_weight ? `(cfg ${comp.configured_weight}%)` : ''}
                        </div>
                      </div>
                      <div className="flex-1 h-2.5 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
                        {comp.available && comp.score !== null && (
                          <div
                            className="h-full rounded-full bg-brand-600 transition-all duration-500"
                            style={{ width: `${comp.score}%` }}
                          />
                        )}
                      </div>
                      <div className="w-16 text-right text-sm font-semibold tabular-nums">
                        {comp.available && comp.score !== null ? `${comp.score}%` : 'N/A'}
                      </div>
                      {isOpen ? <ChevronUp className="w-4 h-4 text-slate-400" /> : <ChevronDown className="w-4 h-4 text-slate-400" />}
                    </button>
                    {isOpen && (
                      <div className="mt-3 ml-0 sm:ml-44 pl-0 sm:pl-4 border-l-0 sm:border-l-2 border-brand-200 dark:border-brand-800 text-xs text-slate-600 dark:text-slate-300 space-y-1.5">
                        <p>{comp.explanation}</p>
                        {comp.evidence?.length > 0 && (
                          <ul className="list-disc list-inside text-slate-500 dark:text-slate-400 space-y-0.5">
                            {comp.evidence.map((ev, i) => (
                              <li key={i}>{ev}</li>
                            ))}
                          </ul>
                        )}
                      </div>
                    )}
                  </div>
                )
              })}
            </div>
          </div>

          {/* Requirement-level semantic matches & Quality issues */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="card p-5 space-y-3">
              <h3 className="font-semibold text-base flex items-center gap-2">
                <Target className="w-4 h-4 text-brand-600" /> Requirement-Level Semantic Alignment
              </h3>
              <div className="space-y-2.5 max-h-96 overflow-y-auto pr-1">
                {currentAnalysis.match.requirement_matches.map((rm, idx) => (
                  <div key={idx} className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60 space-y-1.5">
                    <div className="flex items-start justify-between gap-2">
                      <p className="text-xs font-medium">{rm.requirement}</p>
                      <div className="flex items-center gap-1.5 shrink-0">
                        {rm.evidence_status && (
                          <span className="text-[10px] uppercase font-semibold px-1.5 py-0.5 rounded bg-slate-200/80 dark:bg-slate-700 text-slate-600 dark:text-slate-300">
                            {rm.evidence_status}
                          </span>
                        )}
                        <SkillBadge
                          label={`${rm.similarity}%`}
                          variant={rm.alignment === 'strong' ? 'matched' : rm.alignment === 'partial' ? 'missing_pref' : 'missing_req'}
                        />
                      </div>
                    </div>
                    <p className="text-[11px] text-slate-500 dark:text-slate-400 line-clamp-2">
                      Evidence (PII-filtered): {rm.best_resume_evidence}
                    </p>
                  </div>
                ))}
                {currentAnalysis.match.requirement_matches.length === 0 && (
                  <p className="text-xs text-slate-500">No discrete responsibility lines detected in the JD.</p>
                )}
              </div>
            </div>

            <div className="card p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="font-semibold text-base">Resume Quality Audit</h3>
                <span className="text-xs font-bold text-brand-600">{currentAnalysis.quality.quality_score}/100</span>
              </div>
              <div className="space-y-2 max-h-80 overflow-y-auto pr-1">
                {currentAnalysis.quality.issues.length === 0 ? (
                  <div className="flex items-center gap-2 text-xs text-emerald-600 p-3 bg-emerald-50 dark:bg-emerald-950/30 rounded-lg">
                    <CheckCircle2 className="w-4 h-4" /> No major automated quality issues detected!
                  </div>
                ) : (
                  currentAnalysis.quality.issues.map((issue, idx) => (
                    <div key={idx} className="p-3 rounded-lg border border-slate-200 dark:border-slate-800 text-xs space-y-1">
                      <div className="flex items-center justify-between">
                        <span className="font-semibold">{issue.title}</span>
                        <span
                          className={`uppercase text-[10px] font-bold px-1.5 py-0.5 rounded ${
                            issue.severity === 'high'
                              ? 'bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300'
                              : issue.severity === 'medium'
                              ? 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300'
                              : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300'
                          }`}
                        >
                          {issue.severity}
                        </span>
                      </div>
                      <p className="text-slate-500">{issue.detail}</p>
                      <p className="text-brand-700 dark:text-brand-300">→ {issue.suggestion}</p>
                    </div>
                  ))
                )}
              </div>
              <p className="text-[11px] text-slate-400">{currentAnalysis.quality.limitations_note}</p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
