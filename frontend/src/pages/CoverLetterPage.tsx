import React, { useState } from 'react'
import { Check, Copy, Download, FileText, Loader2, RefreshCw } from 'lucide-react'
import { api } from '../lib/api'
import { useAnalysis } from '../context/AnalysisContext'
import { useAuth } from '../context/AuthContext'
import { EmptyState } from '../components/EmptyState'

export function CoverLetterPage() {
  const { currentAnalysis } = useAnalysis()
  const { aiConsent } = useAuth()
  const [companyName, setCompanyName] = useState(currentAnalysis?.company || '')
  const [jobRole, setJobRole] = useState(currentAnalysis?.job_title || '')
  const [tone, setTone] = useState<'professional' | 'concise' | 'enthusiastic'>('professional')
  const [notes, setNotes] = useState('')
  const [useGemini, setUseGemini] = useState(false)
  const [content, setContent] = useState('')
  const [meta, setMeta] = useState<{ mode: string; grounding_notice: string } | null>(null)
  const [loading, setLoading] = useState(false)
  const [copied, setCopied] = useState(false)
  const [error, setError] = useState<string | null>(null)

  if (!currentAnalysis) {
    return (
      <EmptyState
        icon={<FileText className="w-6 h-6" />}
        title="Analyze a resume first"
        description="Cover letters are generated strictly from verified details in your resume, the target job description, and any extra notes you supply."
        actionLabel="Analyze a Resume"
        actionTo="/analyze"
      />
    )
  }

  const handleGenerate = async (e?: React.FormEvent) => {
    e?.preventDefault()
    if (!companyName.trim() || !jobRole.trim()) {
      setError('Enter both company name and target job role.')
      return
    }
    setError(null)
    setLoading(true)
    try {
      const res = await api.coverLetter({
        analysis_id: currentAnalysis.analysis_id,
        company_name: companyName.trim(),
        job_role: jobRole.trim(),
        tone,
        additional_notes: notes,
        use_gemini: useGemini,
        ai_consent: aiConsent,
      })
      setContent(res.cover_letter)
      setMeta({ mode: res.mode, grounding_notice: res.grounding_notice })
    } catch (err: any) {
      setError(err.message || 'Cover letter generation failed.')
    } finally {
      setLoading(false)
    }
  }

  const handleCopy = () => {
    navigator.clipboard.writeText(content)
    setCopied(true)
    setTimeout(() => setCopied(false), 1500)
  }

  const handleDownload = () => {
    const blob = new Blob([content], { type: 'text/plain;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `cover_letter_${companyName.toLowerCase().replace(/\W+/g, '_') || 'role'}.txt`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">AI Cover Letter Generator</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
          Grounded cover letters tailored to your resume and job description with professional, concise, or enthusiastic tones.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <form onSubmit={handleGenerate} className="card p-5 space-y-4">
          <div>
            <label className="label-text" htmlFor="cl-company">Company Name</label>
            <input
              id="cl-company"
              value={companyName}
              onChange={(e) => setCompanyName(e.target.value)}
              placeholder="e.g., Anthropic"
              className="input-field"
              required
            />
          </div>
          <div>
            <label className="label-text" htmlFor="cl-role">Job Role</label>
            <input
              id="cl-role"
              value={jobRole}
              onChange={(e) => setJobRole(e.target.value)}
              placeholder="e.g., Backend Software Engineer"
              className="input-field"
              required
            />
          </div>
          <div>
            <label className="label-text" htmlFor="cl-tone">Tone</label>
            <select id="cl-tone" value={tone} onChange={(e) => setTone(e.target.value as any)} className="input-field">
              <option value="professional">Professional</option>
              <option value="concise">Concise</option>
              <option value="enthusiastic">Enthusiastic</option>
            </select>
          </div>
          <div>
            <label className="label-text" htmlFor="cl-notes">Extra Verified Notes (Optional)</label>
            <textarea
              id="cl-notes"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              rows={3}
              placeholder="e.g., Why this company excites you, relocation availability..."
              className="input-field text-xs"
            />
          </div>
          <label className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300">
            <input
              type="checkbox"
              checked={useGemini}
              onChange={(e) => setUseGemini(e.target.checked)}
              className="rounded border-slate-300 text-brand-600"
            />
            Use Gemini AI (if consented & configured)
          </label>
          {error && <p className="text-xs text-rose-600">{error}</p>}
          <button type="submit" disabled={loading} className="btn-primary w-full">
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <FileText className="w-4 h-4" />}
            Generate Cover Letter
          </button>
        </form>

        <div className="card p-5 lg:col-span-2 flex flex-col space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="font-semibold text-sm">Generated Draft (Editable)</h2>
            {content && (
              <div className="flex gap-2">
                <button type="button" onClick={() => handleGenerate()} className="btn-secondary py-1.5 px-3 text-xs">
                  <RefreshCw className="w-3.5 h-3.5" /> Regenerate
                </button>
                <button type="button" onClick={handleCopy} className="btn-secondary py-1.5 px-3 text-xs">
                  {copied ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
                  {copied ? 'Copied' : 'Copy'}
                </button>
                <button type="button" onClick={handleDownload} className="btn-primary py-1.5 px-3 text-xs">
                  <Download className="w-3.5 h-3.5" /> Download .TXT
                </button>
              </div>
            )}
          </div>
          <textarea
            value={content}
            onChange={(e) => setContent(e.target.value)}
            rows={16}
            placeholder="Your tailored cover letter will appear here for editing, copying, and downloading..."
            className="input-field flex-1 text-sm leading-relaxed"
          />
          {meta && (
            <p className="text-[11px] text-slate-500">
              Mode: <strong>{meta.mode}</strong> · {meta.grounding_notice}
            </p>
          )}
        </div>
      </div>
    </div>
  )
}
