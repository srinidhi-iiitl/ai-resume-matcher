import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Bookmark,
  Briefcase,
  Calendar,
  ExternalLink,
  FileCheck2,
  Loader2,
  MapPin,
  Search,
  ShieldAlert,
} from 'lucide-react'
import { api } from '../lib/api'
import { useAnalysis } from '../context/AnalysisContext'
import { useAuth } from '../context/AuthContext'
import { SkillBadge } from '../components/SkillBadge'

const PRESET_QUERIES = [
  'Software Development Engineer Intern',
  'Entry Level Software Engineer',
  'Backend Python Developer',
  'Frontend React Developer',
  'Full Stack Developer',
  'AI ML Engineer',
  'Data Scientist',
  'Java Developer',
]

export function JobsPage() {
  const { currentAnalysis, setLastJdText } = useAnalysis()
  const { user } = useAuth()
  const navigate = useNavigate()

  const prefs = user?.career_preferences
  const [query, setQuery] = useState(prefs?.target_role || 'Software Engineer Intern')
  const [location, setLocation] = useState(prefs?.preferred_location || 'India')
  const [country, setCountry] = useState('in')
  const [workMode, setWorkMode] = useState<'all' | 'remote' | 'hybrid' | 'on-site'>('all')
  const [employmentType, setEmploymentType] = useState(prefs?.job_type || 'all')
  const [datePosted, setDatePosted] = useState('all')
  const [experienceLevel, setExperienceLevel] = useState(prefs?.experience_level || 'all')

  // Apply onboarding/settings career defaults when user finishes loading
  useEffect(() => {
    if (!prefs) return
    if (prefs.target_role) setQuery(prefs.target_role)
    if (prefs.preferred_location) setLocation(prefs.preferred_location)
    if (prefs.job_type) setEmploymentType(prefs.job_type)
    if (prefs.experience_level) setExperienceLevel(prefs.experience_level)
  }, [user?.id])
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<any>(null)
  const [savedIds, setSavedIds] = useState<Record<string, boolean>>({})
  const [expandedId, setExpandedId] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const runSearch = async (overrideQuery?: string, cursor?: string) => {
    const q = (overrideQuery ?? query).trim()
    if (!q) return
    setError(null)
    setLoading(true)
    try {
      const res = await api.searchJobs({
        query: q,
        location: location.trim(),
        country,
        work_mode: workMode,
        employment_type: employmentType,
        date_posted: datePosted,
        experience_level: experienceLevel,
        cursor: cursor || undefined,
        limit: 10,
        resume_id: currentAnalysis?.resume_id || undefined,
      })
      setResult(res)
    } catch (err: any) {
      setError(err.message || 'Job search failed. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  const handleSave = async (job: any) => {
    try {
      await api.saveDiscoveredJob({
        title: job.title,
        company: job.company,
        description: job.description,
        apply_url: job.apply_url,
        source: job.source,
        location: job.location,
      })
      setSavedIds((p) => ({ ...p, [job.external_id]: true }))
    } catch (err: any) {
      setError(err.message || 'Could not save job listing.')
    }
  }

  const handleAnalyzeSelected = (job: any) => {
    setLastJdText(job.description || '')
    navigate('/analyze', {
      state: { prefillJd: job.description, prefillTitle: job.title, prefillCompany: job.company },
    })
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Job & Internship Discovery</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Live postings retrieved from JSearch (<code className="font-mono text-xs">/search-v2</code>) and ranked against your uploaded resume. Never fabricates listings, salaries, or URLs.
          </p>
        </div>
        {result?.quota && (result.quota.remaining || result.quota.cached) && (
          <div className="text-[11px] px-2.5 py-1 rounded-full border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-500">
            {result.quota.cached ? 'Served from 15-min cache (0 API calls)' : `API quota remaining: ${result.quota.remaining ?? '—'}${result.quota.limit ? '/' + result.quota.limit : ''}`}
          </div>
        )}
      </div>

      {/* Role preset pills */}
      <div className="flex flex-wrap gap-1.5">
        {PRESET_QUERIES.map((preset) => (
          <button
            key={preset}
            type="button"
            onClick={() => {
              setQuery(preset)
              runSearch(preset)
            }}
            disabled={loading}
            className={`text-xs px-3 py-1 rounded-full border transition ${
              query === preset
                ? 'border-brand-500 bg-brand-50 text-brand-700 dark:bg-brand-600/20 dark:text-brand-300'
                : 'border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 hover:border-brand-400 text-slate-600 dark:text-slate-300'
            }`}
          >
            {preset}
          </button>
        ))}
      </div>

      {/* Search & filters */}
      <form
        onSubmit={(e) => {
          e.preventDefault()
          runSearch()
        }}
        className="card p-5 space-y-3"
      >
        <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
          <div className="md:col-span-2">
            <label className="label-text" htmlFor="job-q">Job Title / Keywords</label>
            <input
              id="job-q"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="e.g., Software Engineer Intern, Backend Python"
              className="input-field"
            />
          </div>
          <div>
            <label className="label-text" htmlFor="job-loc">Location</label>
            <input
              id="job-loc"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              placeholder="e.g., Bengaluru, India"
              className="input-field"
            />
          </div>
          <div>
            <label className="label-text" htmlFor="job-country">Country</label>
            <select id="job-country" value={country} onChange={(e) => setCountry(e.target.value)} className="input-field">
              <option value="in">India (IN)</option>
              <option value="us">United States (US)</option>
              <option value="gb">United Kingdom (GB)</option>
              <option value="ca">Canada (CA)</option>
              <option value="de">Germany (DE)</option>
              <option value="any">Global / Any</option>
            </select>
          </div>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 items-end">
          <div>
            <label className="label-text" htmlFor="job-mode">Work Mode</label>
            <select id="job-mode" value={workMode} onChange={(e) => setWorkMode(e.target.value as any)} className="input-field">
              <option value="all">All modes</option>
              <option value="remote">Remote</option>
              <option value="hybrid">Hybrid</option>
              <option value="on-site">On-site</option>
            </select>
          </div>
          <div>
            <label className="label-text" htmlFor="job-emp">Employment Type</label>
            <select id="job-emp" value={employmentType} onChange={(e) => setEmploymentType(e.target.value)} className="input-field">
              <option value="all">All types</option>
              <option value="INTERN">Internship</option>
              <option value="FULLTIME">Full-time</option>
              <option value="PARTTIME">Part-time</option>
              <option value="CONTRACTOR">Contract</option>
            </select>
          </div>
          <div>
            <label className="label-text" htmlFor="job-date">Posted Date</label>
            <select id="job-date" value={datePosted} onChange={(e) => setDatePosted(e.target.value)} className="input-field">
              <option value="all">Any time</option>
              <option value="today">Today</option>
              <option value="3days">Last 3 days</option>
              <option value="week">Last week</option>
              <option value="month">Last month</option>
            </select>
          </div>
          <div>
            <label className="label-text" htmlFor="job-exp">Experience</label>
            <select id="job-exp" value={experienceLevel} onChange={(e) => setExperienceLevel(e.target.value)} className="input-field">
              <option value="all">All levels</option>
              <option value="intern">Intern / Trainee</option>
              <option value="entry">Entry / Fresher</option>
              <option value="mid">Mid-level</option>
              <option value="senior">Senior / Lead</option>
            </select>
          </div>
          <button type="submit" disabled={loading} className="btn-primary w-full col-span-2 sm:col-span-1">
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Search className="w-4 h-4" />}
            Search Live Jobs
          </button>
        </div>
      </form>

      {!currentAnalysis && (
        <div className="rounded-xl border border-brand-200 dark:border-brand-800/60 bg-brand-50/50 dark:bg-brand-950/20 px-4 py-2.5 text-xs text-slate-700 dark:text-slate-300">
          Tip: Analyze a resume first on the <strong>Analyze Resume</strong> page to automatically rank these real listings with personalized match scores and skill gaps.
        </div>
      )}

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 dark:bg-rose-950/30 p-3 text-xs text-rose-700 dark:text-rose-300">
          {error}
        </div>
      )}

      {result?.status === 'credentials_required' && (
        <div className="card p-6 border-amber-200 dark:border-amber-800 bg-amber-50/60 dark:bg-amber-950/20 space-y-2">
          <div className="flex items-center gap-2 font-semibold text-sm text-amber-800 dark:text-amber-300">
            <ShieldAlert className="w-4 h-4" /> Real Job API Credentials Required
          </div>
          <ul className="list-disc list-inside text-xs text-slate-700 dark:text-slate-300 space-y-1">
            {(result.setup_instructions || []).map((line: string, i: number) => (
              <li key={i}>{line}</li>
            ))}
          </ul>
        </div>
      )}

      {result?.status === 'provider_error' && (
        <div className="card p-5 border-rose-200 dark:border-rose-800 bg-rose-50/60 dark:bg-rose-950/20 text-xs text-rose-700 dark:text-rose-300">
          Live job provider returned an error: <strong>{(result.errors || []).join(', ')}</strong>. Please try again later or check your RapidAPI quota.
        </div>
      )}

      {result?.status === 'no_results' && (
        <div className="card p-8 text-center text-sm text-slate-500">
          No live postings matched your current filters. Try broadening the location, date, or experience filter.
        </div>
      )}

      {result?.jobs?.length > 0 && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
            <span>
              Showing <strong>{result.count}</strong> live listing(s) from <strong>{result.provider_used}</strong>
              {result.ranking_backend && result.ranking_backend !== 'none' ? ` · Ranked with ${result.ranking_backend}` : ''}
            </span>
            <span className="text-[11px]">Scores are estimated relevance indicators, not employer ATS decisions.</span>
          </div>

          {result.jobs.map((job: any) => {
            const isExpanded = expandedId === job.external_id
            return (
              <div key={job.external_id} className="card p-5 space-y-3">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div className="flex items-start gap-3 min-w-0 flex-1">
                    {job.company_logo ? (
                      <img
                        src={job.company_logo}
                        alt={`${job.company} logo`}
                        className="w-10 h-10 rounded-lg object-contain border border-slate-200 dark:border-slate-700 bg-white shrink-0"
                        onError={(e) => { (e.currentTarget as HTMLImageElement).style.display = 'none' }}
                      />
                    ) : (
                      <div className="w-10 h-10 rounded-lg bg-slate-100 dark:bg-slate-800 flex items-center justify-center shrink-0">
                        <Briefcase className="w-4 h-4 text-slate-400" />
                      </div>
                    )}
                    <div className="min-w-0">
                      <h2 className="text-base font-semibold leading-snug">{job.title}</h2>
                      <div className="text-xs text-slate-500 mt-1 flex flex-wrap items-center gap-x-2.5 gap-y-1">
                        <span className="font-medium text-slate-700 dark:text-slate-300">{job.company}</span>
                        <span className="inline-flex items-center gap-1"><MapPin className="w-3 h-3" /> {job.location}</span>
                        <SkillBadge label={job.work_mode} variant="transferable" />
                        {job.employment_type && <SkillBadge label={job.employment_type} variant="neutral" />}
                        {job.posted_at && (
                          <span className="inline-flex items-center gap-1"><Calendar className="w-3 h-3" /> {job.posted_at}</span>
                        )}
                        <span>Source: {job.source}</span>
                      </div>
                      {job.salary && (
                        <div className="text-xs font-semibold text-emerald-700 dark:text-emerald-400 mt-1">
                          Salary: {job.salary}
                        </div>
                      )}
                    </div>
                  </div>

                  {typeof job.match_score === 'number' && (
                    <div className="text-right shrink-0">
                      <div className="text-2xl font-bold text-brand-600 tabular-nums">{job.match_score}%</div>
                      <div className="text-[10px] uppercase tracking-wide text-slate-400">estimated fit</div>
                    </div>
                  )}
                </div>

                {job.relevance_reason && (
                  <p className="text-xs text-slate-600 dark:text-slate-300 bg-slate-50 dark:bg-slate-800/60 px-3 py-2 rounded-lg">
                    <strong>Why relevant:</strong> {job.relevance_reason}
                  </p>
                )}

                <p className={`text-xs text-slate-600 dark:text-slate-300 whitespace-pre-line ${isExpanded ? '' : 'line-clamp-3'}`}>
                  {job.description}
                </p>
                {job.description?.length > 260 && (
                  <button
                    type="button"
                    onClick={() => setExpandedId(isExpanded ? null : job.external_id)}
                    className="text-xs font-medium text-brand-600 hover:underline"
                  >
                    {isExpanded ? 'Show less' : 'Read full job description'}
                  </button>
                )}

                {(job.matched_skills?.length > 0 || job.missing_skills?.length > 0) && (
                  <div className="flex flex-wrap gap-1.5">
                    {job.matched_skills?.map((s: string) => <SkillBadge key={s} label={s} variant="matched" />)}
                    {job.missing_skills?.map((s: string) => <SkillBadge key={s} label={`Missing: ${s}`} variant="missing_req" />)}
                  </div>
                )}

                {job.recommendations?.length > 0 && (
                  <ul className="list-disc list-inside text-[11px] text-slate-500 dark:text-slate-400 space-y-0.5">
                    {job.recommendations.map((rec: string, i: number) => <li key={i}>{rec}</li>)}
                  </ul>
                )}

                <div className="flex flex-wrap gap-2 pt-1">
                  {job.apply_url && (
                    <a href={job.apply_url} target="_blank" rel="noopener noreferrer" className="btn-primary py-1.5 px-3 text-xs">
                      Apply on {job.source} <ExternalLink className="w-3.5 h-3.5" />
                    </a>
                  )}
                  <button type="button" onClick={() => handleAnalyzeSelected(job)} className="btn-secondary py-1.5 px-3 text-xs">
                    <FileCheck2 className="w-3.5 h-3.5" /> Full Analysis & Tailor
                  </button>
                  <button
                    type="button"
                    onClick={() => handleSave(job)}
                    disabled={savedIds[job.external_id]}
                    className="btn-secondary py-1.5 px-3 text-xs"
                  >
                    <Bookmark className="w-3.5 h-3.5" /> {savedIds[job.external_id] ? 'Saved' : 'Save Job'}
                  </button>
                </div>
              </div>
            )
          })}

          {result.next_cursor && (
            <div className="flex justify-center pt-2">
              <button
                type="button"
                onClick={() => runSearch(undefined, result.next_cursor)}
                disabled={loading}
                className="btn-secondary text-xs"
              >
                {loading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : null}
                Load Next Page
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
