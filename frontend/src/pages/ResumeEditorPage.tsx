import React, { useState } from 'react'
import {
  Download,
  FileText,
  Loader2,
  Plus,
  Redo2,
  RefreshCw,
  Sparkles,
  Trash2,
  Undo2,
} from 'lucide-react'
import { api } from '../lib/api'
import { useAnalysis } from '../context/AnalysisContext'

interface EditableEntry {
  title: string
  date_range?: string
  bullets: string[]
}

interface EditableResume {
  contact: { name: string; email: string; phone: string; location: string }
  links: Array<{ type: string; url: string }>
  summary: string
  skills: string[]
  experience: EditableEntry[]
  projects: EditableEntry[]
  education: Array<{ details: string; date_range?: string }>
  achievements: string[]
  certifications: string[]
}

function buildInitialResume(analysis: any): EditableResume {
  const p = analysis?.parsed_resume
  if (!p) {
    return {
      contact: { name: '', email: '', phone: '', location: '' },
      links: [],
      summary: '',
      skills: [],
      experience: [{ title: '', date_range: '', bullets: [''] }],
      projects: [],
      education: [{ details: '', date_range: '' }],
      achievements: [],
      certifications: [],
    }
  }
  return {
    contact: {
      name: p.contact?.name || '',
      email: p.contact?.email || '',
      phone: p.contact?.phone || '',
      location: p.contact?.location || '',
    },
    links: p.links || [],
    summary: p.summary || '',
    skills: (p.skills || []).map((s: any) => s.display_name || String(s)),
    experience: (p.experience || []).concat(p.internships || []).map((e: any) => ({
      title: e.title || '',
      date_range: e.date_range || '',
      bullets: (e.bullets && e.bullets.length ? e.bullets : ['']),
    })),
    projects: (p.projects || []).map((e: any) => ({
      title: e.title || '',
      date_range: e.date_range || '',
      bullets: (e.bullets && e.bullets.length ? e.bullets : ['']),
    })),
    education: (p.education || []).map((e: any) => ({
      details: e.details || e.degree || '',
      date_range: e.date_range || '',
    })),
    achievements: p.achievements || [],
    certifications: p.certifications || [],
  }
}

export function ResumeEditorPage() {
  const { currentAnalysis, setCurrentAnalysis, lastJdText, acceptedSuggestions, clearAcceptedSuggestions } = useAnalysis()
  const [resume, setResume] = useState<EditableResume>(() => buildInitialResume(currentAnalysis))
  const [past, setPast] = useState<EditableResume[]>([])
  const [future, setFuture] = useState<EditableResume[]>([])
  const [template, setTemplate] = useState<'modern' | 'classic'>('modern')
  const [label, setLabel] = useState('Optimized Resume v2')
  const [skillInput, setSkillInput] = useState('')
  const [beforeScore] = useState<number | null>(currentAnalysis?.match?.overall_score ?? null)
  const [afterScore, setAfterScore] = useState<number | null>(null)
  const [saving, setSaving] = useState(false)
  const [exporting, setExporting] = useState<string | null>(null)
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const commit = (next: EditableResume) => {
    setPast((p) => [...p.slice(-24), resume])
    setFuture([])
    setResume(next)
  }

  const undo = () => {
    if (!past.length) return
    const prev = past[past.length - 1]
    setFuture((f) => [resume, ...f])
    setPast((p) => p.slice(0, -1))
    setResume(prev)
  }

  const redo = () => {
    if (!future.length) return
    const next = future[0]
    setPast((p) => [...p, resume])
    setFuture((f) => f.slice(1))
    setResume(next)
  }

  const applySuggestion = (s: any) => {
    const next = structuredClone(resume)
    if (s.category === 'summary' || (s.section || '').toLowerCase() === 'summary') {
      next.summary = s.suggested_text
    } else if (s.category === 'project_improvement' && next.projects.length > 0) {
      next.projects[0].bullets = [s.suggested_text]
    } else if (next.experience.length > 0) {
      const origNorm = (s.original_text || '').toLowerCase().slice(0, 30)
      let applied = false
      for (const exp of next.experience) {
        const idx = exp.bullets.findIndex((b) => origNorm && b.toLowerCase().includes(origNorm))
        if (idx >= 0) {
          exp.bullets[idx] = s.suggested_text
          applied = true
          break
        }
      }
      if (!applied) next.experience[0].bullets.push(s.suggested_text)
    }
    commit(next)
    setMessage(`Applied "${s.title}" — remember to replace any [PLACEHOLDER] with real verified facts.`)
  }

  const addSkill = () => {
    const trimmed = skillInput.trim()
    if (!trimmed || resume.skills.includes(trimmed)) return
    commit({ ...resume, skills: [...resume.skills, trimmed] })
    setSkillInput('')
  }

  const payloadResume = () => ({
    ...resume,
    skills: resume.skills.map((s) => ({ display_name: s })),
  })

  const unresolvedPlaceholders = Array.from(
    new Set(
      (
        JSON.stringify(resume).match(/\[(?:INSERT|YOUR|CONFIRM|ADD ONE|PLACEHOLDER|X%|N\+|Y\s)[^\]]*\]/gi) || []
      )
    )
  )

  const handleExport = async (kind: 'pdf' | 'docx') => {
    setError(null)
    if (unresolvedPlaceholders.length > 0) {
      const ok = window.confirm(
        `Your resume still contains ${unresolvedPlaceholders.length} unresolved placeholder(s):\n${unresolvedPlaceholders.slice(0, 3).join('\n')}\n\nExport anyway?`
      )
      if (!ok) return
    }
    setExporting(kind)
    try {
      if (kind === 'pdf') await api.exportResumePdf(payloadResume(), template)
      else await api.exportResumeDocx(payloadResume(), template)
      setMessage(`Exported ATS-friendly ${kind.toUpperCase()} (${template} template).`)
    } catch (err: any) {
      setError(err.message || 'Export failed.')
    } finally {
      setExporting(null)
    }
  }

  const handleSaveAndReanalyze = async () => {
    setError(null)
    setSaving(true)
    try {
      const jd = lastJdText || currentAnalysis?.jd_text || ''
      const res = await api.saveAndReanalyzeResume({
        resume: payloadResume(),
        label: label.trim() || 'Optimized Resume',
        parent_resume_id: currentAnalysis?.resume_id || undefined,
        job_description: jd.length >= 20 ? jd : undefined,
        job_title: currentAnalysis?.job_title || 'Target Role',
        company: currentAnalysis?.company || '',
      })
      if (res.match) {
        setAfterScore(res.match.overall_score)
        setCurrentAnalysis({
          analysis_id: res.analysis_id,
          resume_id: res.resume_id,
          job_title: currentAnalysis?.job_title || 'Target Role',
          company: currentAnalysis?.company || '',
          jd_text: jd,
          parsed_resume: res.parsed_resume,
          match: res.match,
          quality: res.quality,
        })
      }
      setMessage(`Saved as v${res.version_number} ("${res.label}")${res.match ? ` · New Score: ${res.match.overall_score}%` : ''}`)
    } catch (err: any) {
      setError(err.message || 'Could not save & reanalyze resume.')
    } finally {
      setSaving(false)
    }
  }

  const delta = beforeScore !== null && afterScore !== null ? Number((afterScore - beforeScore).toFixed(1)) : null

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">AI Resume Editor & Builder</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Apply accepted suggestions, edit every section with undo/redo, preview in A4, export PDF/DOCX, and re-score instantly.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button type="button" onClick={undo} disabled={!past.length} className="btn-secondary py-1.5 px-2.5 text-xs" title="Undo">
            <Undo2 className="w-3.5 h-3.5" /> Undo ({past.length})
          </button>
          <button type="button" onClick={redo} disabled={!future.length} className="btn-secondary py-1.5 px-2.5 text-xs" title="Redo">
            <Redo2 className="w-3.5 h-3.5" /> Redo ({future.length})
          </button>
          <select
            value={template}
            onChange={(e) => setTemplate(e.target.value as any)}
            className="input-field py-1.5 text-xs w-auto"
            aria-label="Resume template"
          >
            <option value="modern">Modern ATS Template</option>
            <option value="classic">Classic ATS Template</option>
          </select>
          <button type="button" onClick={() => handleExport('pdf')} disabled={!!exporting} className="btn-secondary py-1.5 px-3 text-xs">
            {exporting === 'pdf' ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Download className="w-3.5 h-3.5" />}
            PDF
          </button>
          <button type="button" onClick={() => handleExport('docx')} disabled={!!exporting} className="btn-secondary py-1.5 px-3 text-xs">
            {exporting === 'docx' ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <FileText className="w-3.5 h-3.5" />}
            DOCX
          </button>
        </div>
      </div>

      {/* Save & Before/After bar */}
      <div className="card p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2 flex-1 min-w-[240px]">
          <input
            value={label}
            onChange={(e) => setLabel(e.target.value)}
            placeholder="Version label (e.g., Backend v2)"
            className="input-field py-1.5 text-xs max-w-xs"
          />
          <button onClick={handleSaveAndReanalyze} disabled={saving} className="btn-primary py-1.5 px-3.5 text-xs">
            {saving ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <RefreshCw className="w-3.5 h-3.5" />}
            Save Version & Reanalyze
          </button>
        </div>

        {(beforeScore !== null || afterScore !== null) && (
          <div className="flex items-center gap-3 text-xs">
            {beforeScore !== null && <span>Before: <strong>{beforeScore}%</strong></span>}
            {afterScore !== null && <span>After: <strong className="text-brand-600">{afterScore}%</strong></span>}
            {delta !== null && (
              <span className={`font-bold px-2 py-0.5 rounded-full ${delta >= 0 ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-300' : 'bg-rose-50 text-rose-700 dark:bg-rose-950/40 dark:text-rose-300'}`}>
                {delta >= 0 ? '+' : ''}{delta} pts
              </span>
            )}
          </div>
        )}
      </div>

      {acceptedSuggestions.length > 0 && (
        <div className="card p-4 border-brand-200 dark:border-brand-800 space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-brand-700 dark:text-brand-300 flex items-center gap-1.5">
              <Sparkles className="w-3.5 h-3.5" /> Accepted AI Suggestions Ready to Apply ({acceptedSuggestions.length})
            </span>
            <button onClick={clearAcceptedSuggestions} className="text-[11px] text-slate-400 hover:text-slate-600">Clear queue</button>
          </div>
          <div className="flex flex-wrap gap-2">
            {acceptedSuggestions.map((s) => (
              <button
                key={s.id}
                type="button"
                onClick={() => applySuggestion(s)}
                className="text-xs px-3 py-1.5 rounded-lg border border-brand-200 dark:border-brand-700 bg-brand-50 dark:bg-brand-950/30 hover:bg-brand-100 text-brand-700 dark:text-brand-300 font-medium"
              >
                + Apply: {s.title}
              </button>
            ))}
          </div>
        </div>
      )}

      {message && <p className="text-xs text-emerald-600 dark:text-emerald-400">{message}</p>}
      {error && <p className="text-xs text-rose-600">{error}</p>}

      {/* Side-by-side Editor + Live A4 Preview */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-5 items-start">
        {/* Editor panel */}
        <div className="card p-5 space-y-5 max-h-[820px] overflow-y-auto">
          <div className="space-y-3">
            <h2 className="text-xs font-bold uppercase tracking-wide text-slate-500">Personal Details</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              <input value={resume.contact.name} onChange={(e) => commit({ ...resume, contact: { ...resume.contact, name: e.target.value } })} placeholder="Full Name" className="input-field py-2 text-xs" />
              <input value={resume.contact.email} onChange={(e) => commit({ ...resume, contact: { ...resume.contact, email: e.target.value } })} placeholder="Email" className="input-field py-2 text-xs" />
              <input value={resume.contact.phone} onChange={(e) => commit({ ...resume, contact: { ...resume.contact, phone: e.target.value } })} placeholder="Phone" className="input-field py-2 text-xs" />
              <input value={resume.contact.location} onChange={(e) => commit({ ...resume, contact: { ...resume.contact, location: e.target.value } })} placeholder="Location" className="input-field py-2 text-xs" />
            </div>
          </div>

          <div className="space-y-2">
            <h2 className="text-xs font-bold uppercase tracking-wide text-slate-500">Professional Summary</h2>
            <textarea
              value={resume.summary}
              onChange={(e) => commit({ ...resume, summary: e.target.value })}
              rows={3}
              placeholder="Write a concise, grounded summary..."
              className="input-field text-xs"
            />
          </div>

          <div className="space-y-2">
            <h2 className="text-xs font-bold uppercase tracking-wide text-slate-500">Technical Skills</h2>
            <div className="flex gap-2">
              <input
                value={skillInput}
                onChange={(e) => setSkillInput(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), addSkill())}
                placeholder="Add a verified skill (Enter)"
                className="input-field py-1.5 text-xs"
              />
              <button type="button" onClick={addSkill} className="btn-secondary py-1.5 px-3 text-xs"><Plus className="w-3.5 h-3.5" /></button>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {resume.skills.map((s) => (
                <span key={s} className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-xs">
                  {s}
                  <button onClick={() => commit({ ...resume, skills: resume.skills.filter((x) => x !== s) })} className="text-slate-400 hover:text-rose-500" aria-label={`Remove ${s}`}>×</button>
                </span>
              ))}
            </div>
          </div>

          {(['experience', 'projects'] as const).map((sec) => (
            <div key={sec} className="space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-xs font-bold uppercase tracking-wide text-slate-500">{sec}</h2>
                <button
                  type="button"
                  onClick={() => commit({ ...resume, [sec]: [...resume[sec], { title: '', date_range: '', bullets: [''] }] })}
                  className="text-xs font-medium text-brand-600 hover:underline flex items-center gap-1"
                >
                  <Plus className="w-3 h-3" /> Add {sec === 'experience' ? 'Role' : 'Project'}
                </button>
              </div>
              {resume[sec].map((entry, idx) => (
                <div key={idx} className="p-3 rounded-lg border border-slate-200 dark:border-slate-800 space-y-2">
                  <div className="flex gap-2">
                    <input
                      value={entry.title}
                      onChange={(e) => {
                        const list = structuredClone(resume[sec])
                        list[idx].title = e.target.value
                        commit({ ...resume, [sec]: list })
                      }}
                      placeholder={sec === 'experience' ? 'Role | Company' : 'Project Title'}
                      className="input-field py-1.5 text-xs flex-1"
                    />
                    <input
                      value={entry.date_range || ''}
                      onChange={(e) => {
                        const list = structuredClone(resume[sec])
                        list[idx].date_range = e.target.value
                        commit({ ...resume, [sec]: list })
                      }}
                      placeholder="Date range"
                      className="input-field py-1.5 text-xs w-32"
                    />
                    <button
                      type="button"
                      onClick={() => commit({ ...resume, [sec]: resume[sec].filter((_, i) => i !== idx) })}
                      className="p-1.5 text-slate-400 hover:text-rose-600"
                      aria-label="Remove entry"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                  {entry.bullets.map((b, bIdx) => (
                    <div key={bIdx} className="flex gap-1.5 items-start">
                      <textarea
                        value={b}
                        onChange={(e) => {
                          const list = structuredClone(resume[sec])
                          list[idx].bullets[bIdx] = e.target.value
                          commit({ ...resume, [sec]: list })
                        }}
                        rows={2}
                        placeholder="Action verb + technical work + real metric..."
                        className="input-field py-1.5 text-xs flex-1"
                      />
                      {entry.bullets.length > 1 && (
                        <button
                          type="button"
                          onClick={() => {
                            const list = structuredClone(resume[sec])
                            list[idx].bullets = list[idx].bullets.filter((_, i) => i !== bIdx)
                            commit({ ...resume, [sec]: list })
                          }}
                          className="text-slate-400 hover:text-rose-500 mt-2"
                        >
                          ×
                        </button>
                      )}
                    </div>
                  ))}
                  <button
                    type="button"
                    onClick={() => {
                      const list = structuredClone(resume[sec])
                      list[idx].bullets.push('')
                      commit({ ...resume, [sec]: list })
                    }}
                    className="text-[11px] text-brand-600 hover:underline"
                  >
                    + Add bullet
                  </button>
                </div>
              ))}
            </div>
          ))}

          <div className="space-y-2">
            <h2 className="text-xs font-bold uppercase tracking-wide text-slate-500">Education</h2>
            {resume.education.map((ed, idx) => (
              <div key={idx} className="flex gap-2">
                <input
                  value={ed.details}
                  onChange={(e) => {
                    const list = structuredClone(resume.education)
                    list[idx].details = e.target.value
                    commit({ ...resume, education: list })
                  }}
                  placeholder="Degree, University, GPA"
                  className="input-field py-1.5 text-xs flex-1"
                />
                <input
                  value={ed.date_range || ''}
                  onChange={(e) => {
                    const list = structuredClone(resume.education)
                    list[idx].date_range = e.target.value
                    commit({ ...resume, education: list })
                  }}
                  placeholder="Years"
                  className="input-field py-1.5 text-xs w-28"
                />
              </div>
            ))}
          </div>
        </div>

        {/* Live A4 Preview */}
        <div className="card p-3 bg-slate-200/70 dark:bg-slate-800/60 overflow-x-auto">
          <div className="bg-white text-slate-900 mx-auto w-full max-w-[600px] min-h-[780px] p-8 shadow-md rounded-sm text-[11px] leading-relaxed">
            <div className={`border-b-2 pb-2 mb-3 ${template === 'modern' ? 'border-brand-700' : 'border-slate-900'}`}>
              <h2 className="text-xl font-bold tracking-tight">{resume.contact.name || 'Your Name'}</h2>
              <p className="text-[10px] text-slate-600 mt-0.5">
                {[resume.contact.email, resume.contact.phone, resume.contact.location].filter(Boolean).join('  |  ') || 'email@example.com  |  City, Country'}
              </p>
            </div>

            {resume.summary && (
              <section className="mb-3">
                <h3 className={`text-[10px] font-bold uppercase tracking-wider border-b border-slate-200 pb-0.5 mb-1 ${template === 'modern' ? 'text-brand-700' : 'text-slate-900'}`}>
                  Professional Summary
                </h3>
                <p>{resume.summary}</p>
              </section>
            )}

            {resume.skills.length > 0 && (
              <section className="mb-3">
                <h3 className={`text-[10px] font-bold uppercase tracking-wider border-b border-slate-200 pb-0.5 mb-1 ${template === 'modern' ? 'text-brand-700' : 'text-slate-900'}`}>
                  Technical Skills
                </h3>
                <p>{resume.skills.join(', ')}</p>
              </section>
            )}

            {resume.experience.length > 0 && (
              <section className="mb-3">
                <h3 className={`text-[10px] font-bold uppercase tracking-wider border-b border-slate-200 pb-0.5 mb-1 ${template === 'modern' ? 'text-brand-700' : 'text-slate-900'}`}>
                  Experience
                </h3>
                <div className="space-y-2">
                  {resume.experience.map((e, i) => (
                    <div key={i}>
                      <div className="flex justify-between font-semibold">
                        <span>{e.title || 'Role | Company'}</span>
                        <span className="text-[9.5px] font-normal text-slate-500">{e.date_range}</span>
                      </div>
                      <ul className="list-disc list-inside space-y-0.5 mt-0.5">
                        {e.bullets.filter(Boolean).map((b, bi) => (
                          <li key={bi}>{b}</li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>
              </section>
            )}

            {resume.projects.length > 0 && (
              <section className="mb-3">
                <h3 className={`text-[10px] font-bold uppercase tracking-wider border-b border-slate-200 pb-0.5 mb-1 ${template === 'modern' ? 'text-brand-700' : 'text-slate-900'}`}>
                  Projects
                </h3>
                <div className="space-y-2">
                  {resume.projects.map((p, i) => (
                    <div key={i}>
                      <div className="flex justify-between font-semibold">
                        <span>{p.title || 'Project Title'}</span>
                        <span className="text-[9.5px] font-normal text-slate-500">{p.date_range}</span>
                      </div>
                      <ul className="list-disc list-inside space-y-0.5 mt-0.5">
                        {p.bullets.filter(Boolean).map((b, bi) => (
                          <li key={bi}>{b}</li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>
              </section>
            )}

            {resume.education.some((e) => e.details) && (
              <section className="mb-3">
                <h3 className={`text-[10px] font-bold uppercase tracking-wider border-b border-slate-200 pb-0.5 mb-1 ${template === 'modern' ? 'text-brand-700' : 'text-slate-900'}`}>
                  Education
                </h3>
                {resume.education.filter((e) => e.details).map((e, i) => (
                  <div key={i} className="flex justify-between">
                    <span className="font-medium">{e.details}</span>
                    <span className="text-[9.5px] text-slate-500">{e.date_range}</span>
                  </div>
                ))}
              </section>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
