import React, { useState } from 'react'
import { Loader2, LogOut, ShieldCheck, Trash2, User } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { api } from '../lib/api'

export function ProfilePage() {
  const { user, login, register, logout, aiConsent, setAiConsent } = useAuth()
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [email, setEmail] = useState('')
  const [fullName, setFullName] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setMessage(null)
    setLoading(true)
    try {
      if (mode === 'login') await login(email, password)
      else await register(email, fullName, password)
      setMessage(mode === 'login' ? 'Signed in successfully.' : 'Account created and signed in.')
    } catch (err: any) {
      setError(err.message || 'Authentication failed.')
    } finally {
      setLoading(false)
    }
  }

  const handleDeleteAll = async () => {
    if (!window.confirm('Permanently delete your account and all uploaded resumes/analyses? This cannot be undone.')) return
    try {
      await api.deleteAllData()
      logout()
      setMessage('All account data permanently deleted.')
    } catch (err: any) {
      setError(err.message || 'Deletion failed.')
    }
  }

  if (user) {
    return (
      <div className="max-w-2xl space-y-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Profile & Privacy</h1>
          <p className="text-sm text-slate-500 mt-1">Manage your account, AI processing consent, and personal data rights.</p>
        </div>

        <div className="card p-6 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-11 h-11 rounded-full bg-brand-600 text-white flex items-center justify-center font-bold">
                {user.full_name[0]?.toUpperCase() || 'U'}
              </div>
              <div>
                <div className="font-semibold">{user.full_name}</div>
                <div className="text-xs text-slate-500">{user.email}</div>
              </div>
            </div>
            <button onClick={logout} className="btn-secondary text-xs">
              <LogOut className="w-3.5 h-3.5" /> Sign Out
            </button>
          </div>
        </div>

        <div className="card p-6 space-y-3">
          <h2 className="font-semibold text-sm flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-emerald-600" /> External AI Consent
          </h2>
          <p className="text-xs text-slate-500">
            ResAi never sends your resume text to external AI APIs (Gemini) unless you explicitly opt in below.
          </p>
          <label className="flex items-center gap-2.5 text-sm cursor-pointer">
            <input
              type="checkbox"
              checked={aiConsent}
              onChange={(e) => setAiConsent(e.target.checked)}
              className="rounded border-slate-300 text-brand-600"
            />
            Allow sending sanitized resume excerpts to Gemini when I request AI mode
          </label>
        </div>

        <div className="card p-6 border-rose-200 dark:border-rose-900 space-y-3">
          <h2 className="font-semibold text-sm text-rose-600">Danger Zone — Delete Stored Data</h2>
          <p className="text-xs text-slate-500">
            Permanently remove your account, uploaded resumes, analysis history, interview sessions, and cover letters.
          </p>
          <button onClick={handleDeleteAll} className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-rose-600 hover:bg-rose-700 text-white text-xs font-medium">
            <Trash2 className="w-3.5 h-3.5" /> Permanently Delete Account & Data
          </button>
        </div>

        {message && <p className="text-xs text-emerald-600">{message}</p>}
        {error && <p className="text-xs text-rose-600">{error}</p>}
      </div>
    )
  }

  return (
    <div className="max-w-md mx-auto space-y-6 pt-4">
      <div className="text-center">
        <div className="w-12 h-12 rounded-xl bg-brand-600 text-white flex items-center justify-center mx-auto mb-3">
          <User className="w-6 h-6" />
        </div>
        <h1 className="text-2xl font-bold tracking-tight">{mode === 'login' ? 'Sign In' : 'Create Account'}</h1>
        <p className="text-xs text-slate-500 mt-1">
          Optional — guest mode works immediately. Sign in to keep your private history synced across sessions.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="card p-6 space-y-4">
        <div className="grid grid-cols-2 rounded-lg border border-slate-200 dark:border-slate-700 p-0.5 text-xs">
          <button
            type="button"
            onClick={() => setMode('login')}
            className={`py-1.5 rounded-md font-medium ${mode === 'login' ? 'bg-brand-600 text-white' : 'text-slate-600 dark:text-slate-400'}`}
          >
            Sign In
          </button>
          <button
            type="button"
            onClick={() => setMode('register')}
            className={`py-1.5 rounded-md font-medium ${mode === 'register' ? 'bg-brand-600 text-white' : 'text-slate-600 dark:text-slate-400'}`}
          >
            Register
          </button>
        </div>

        {mode === 'register' && (
          <div>
            <label className="label-text" htmlFor="auth-name">Full Name</label>
            <input id="auth-name" value={fullName} onChange={(e) => setFullName(e.target.value)} className="input-field" required />
          </div>
        )}
        <div>
          <label className="label-text" htmlFor="auth-email">Email</label>
          <input id="auth-email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} className="input-field" required />
        </div>
        <div>
          <label className="label-text" htmlFor="auth-pass">Password</label>
          <input
            id="auth-pass"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            minLength={mode === 'register' ? 8 : 1}
            className="input-field"
            required
          />
        </div>

        {error && <p className="text-xs text-rose-600">{error}</p>}
        {message && <p className="text-xs text-emerald-600">{message}</p>}

        <button type="submit" disabled={loading} className="btn-primary w-full">
          {loading && <Loader2 className="w-4 h-4 animate-spin" />}
          {mode === 'login' ? 'Sign In' : 'Create Account'}
        </button>
      </form>
    </div>
  )
}
