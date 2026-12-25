import type { CareerPreferences } from './types'

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api'

export const TOKEN_KEY = 'resai_token'

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token: string | null): void {
  if (token) localStorage.setItem(TOKEN_KEY, token)
  else localStorage.removeItem(TOKEN_KEY)
}

export class ApiError extends Error {
  status: number
  code?: string
  constructor(message: string, status: number, code?: string) {
    super(message)
    this.status = status
    this.code = code
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken()
  const headers = new Headers(options.headers || {})
  if (token) headers.set('Authorization', `Bearer ${token}`)
  if (!(options.body instanceof FormData) && !headers.has('Content-Type') && options.body) {
    headers.set('Content-Type', 'application/json')
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers })
  if (!res.ok) {
    let msg = `Request failed (${res.status})`
    let code: string | undefined
    try {
      const data = await res.json()
      msg = data?.error?.message || data?.detail || msg
      code = data?.error?.code
    } catch {
      // ignore non-json error body
    }
    throw new ApiError(msg, res.status, code)
  }
  return res.json() as Promise<T>
}

export const api = {
  health: () => request<Record<string, any>>('/health'),
  taxonomyMeta: () => request<Record<string, any>>('/meta/taxonomy'),

  register: (email: string, full_name: string, password: string) =>
    request<{ access_token: string; user: any }>('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ email, full_name, password }),
    }),
  login: (email: string, password: string) =>
    request<{ access_token: string; user: any }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),
  me: () => request<{ user: any }>('/auth/me'),
  completeOnboarding: (payload: {
    completed?: boolean
    skipped?: boolean
    career_preferences?: CareerPreferences
    ai_consent?: boolean
  }) =>
    request<{ user: any }>('/auth/onboarding', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  updateSettings: (payload: Record<string, any>) =>
    request<{ user: any }>('/auth/settings', {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  logout: () => request<{ logged_out: boolean }>('/auth/logout', { method: 'POST' }),
  changePassword: (current_password: string, new_password: string) =>
    request<{ updated: boolean; access_token: string; message: string }>('/auth/change-password', {
      method: 'POST',
      body: JSON.stringify({ current_password, new_password }),
    }),
  exportPersonalData: async () => {
    const token = getToken()
    const headers: Record<string, string> = {}
    if (token) headers['Authorization'] = `Bearer ${token}`
    const res = await fetch(`${API_BASE}/auth/export`, { headers })
    if (!res.ok) {
      let msg = 'Could not export personal data.'
      try {
        const d = await res.json()
        msg = d?.error?.message || d?.detail || msg
      } catch {
        // ignore
      }
      throw new ApiError(msg, res.status)
    }
    const blob = await res.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'resai_personal_data.json'
    document.body.appendChild(a)
    a.click()
    a.remove()
    URL.revokeObjectURL(url)
  },
  deleteAllData: (password: string) =>
    request<{ deleted: boolean; message: string }>('/auth/data', {
      method: 'DELETE',
      body: JSON.stringify({ password }),
    }),

  analyzeFile: (formData: FormData) =>
    request<any>('/analyze', { method: 'POST', body: formData }),
  analyzeText: (payload: Record<string, any>) =>
    request<any>('/analyze/text', { method: 'POST', body: JSON.stringify(payload) }),
  multiJdRank: (payload: Record<string, any>) =>
    request<any>('/analyze/multi-jd', { method: 'POST', body: JSON.stringify(payload) }),

  listAnalyses: () => request<{ analyses: any[] }>('/analyses'),
  getAnalysis: (id: string) => request<any>(`/analyses/${id}`),
  deleteAnalysis: (id: string) => request<{ deleted: boolean }>(`/analyses/${id}`, { method: 'DELETE' }),

  listResumes: () => request<{ resumes: any[] }>('/resumes'),
  uploadResume: (formData: FormData) => request<any>('/resumes/upload', { method: 'POST', body: formData }),
  deleteResume: (id: string) => request<{ deleted: boolean }>(`/resumes/${id}`, { method: 'DELETE' }),
  compareResumes: (payload: { resume_id_a: string; resume_id_b: string; job_description: string }) =>
    request<any>('/resumes/compare', { method: 'POST', body: JSON.stringify(payload) }),

  listJds: () => request<{ job_descriptions: any[] }>('/jds'),
  saveJd: (payload: { title: string; company?: string; raw_text: string }) =>
    request<any>('/jds', { method: 'POST', body: JSON.stringify(payload) }),

  optimize: (payload: Record<string, any>) =>
    request<any>('/assistant/optimize', { method: 'POST', body: JSON.stringify(payload) }),
  coverLetter: (payload: Record<string, any>) =>
    request<any>('/assistant/cover-letter', { method: 'POST', body: JSON.stringify(payload) }),
  listCoverLetters: () => request<{ cover_letters: any[] }>('/assistant/cover-letters'),

  generateInterview: (payload: Record<string, any>) =>
    request<any>('/interview/generate', { method: 'POST', body: JSON.stringify(payload) }),
  evaluateAnswer: (payload: Record<string, any>) =>
    request<any>('/interview/evaluate', { method: 'POST', body: JSON.stringify(payload) }),
  listInterviewSessions: () => request<{ sessions: any[] }>('/interview/sessions'),

  careerRoles: () => request<{ roles: any[] }>('/career/roles'),
  careerRecommendations: (payload: Record<string, any>) =>
    request<any>('/career/recommendations', { method: 'POST', body: JSON.stringify(payload) }),

  searchJobs: (payload: Record<string, any>) =>
    request<any>('/jobs/search', { method: 'POST', body: JSON.stringify(payload) }),
  saveDiscoveredJob: (payload: Record<string, any>) =>
    request<any>('/jobs/save', { method: 'POST', body: JSON.stringify(payload) }),

  downloadPdfReport: async (analysisId: string) => {
    const token = getToken()
    const headers: Record<string, string> = {}
    if (token) headers['Authorization'] = `Bearer ${token}`
    const res = await fetch(`${API_BASE}/reports/${analysisId}/pdf`, { headers })
    if (!res.ok) throw new ApiError('Could not generate PDF report.', res.status)
    const blob = await res.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `resai_report_${analysisId.slice(0, 8)}.pdf`
    document.body.appendChild(a)
    a.click()
    a.remove()
    URL.revokeObjectURL(url)
  },

  exportResumePdf: async (resume: Record<string, any>, template: 'modern' | 'classic') => {
    const res = await fetch(`${API_BASE}/resumes/export/pdf`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ resume, template }),
    })
    if (!res.ok) throw new ApiError('Could not export resume PDF.', res.status)
    const blob = await res.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'resai_optimized_resume.pdf'
    document.body.appendChild(a)
    a.click()
    a.remove()
    URL.revokeObjectURL(url)
  },

  exportResumeDocx: async (resume: Record<string, any>, template: 'modern' | 'classic') => {
    const res = await fetch(`${API_BASE}/resumes/export/docx`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ resume, template }),
    })
    if (!res.ok) throw new ApiError('Could not export resume DOCX.', res.status)
    const blob = await res.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'resai_optimized_resume.docx'
    document.body.appendChild(a)
    a.click()
    a.remove()
    URL.revokeObjectURL(url)
  },

  saveAndReanalyzeResume: (payload: Record<string, any>) =>
    request<any>('/resumes/save-and-reanalyze', { method: 'POST', body: JSON.stringify(payload) }),

  resumeChat: (payload: { analysis_id: string; question: string; use_gemini?: boolean; ai_consent?: boolean }) =>
    request<any>('/assistant/chat', { method: 'POST', body: JSON.stringify(payload) }),
}
