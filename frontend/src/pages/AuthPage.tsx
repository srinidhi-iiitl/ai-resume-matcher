import React, { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { ArrowRight, CheckCircle2, Eye, EyeOff, Loader2, Moon, ShieldCheck, Sun } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'
import { useToast } from '../context/ToastContext'
import { ResAiLogo } from '../components/Logo'

interface AuthPageProps {
  mode: 'login' | 'register'
}

export function AuthPage({ mode }: AuthPageProps) {
  const { user, loading: authLoading, login, register } = useAuth()
  const { theme, toggleTheme } = useTheme()
  const toast = useToast()
  const navigate = useNavigate()
  const location = useLocation()

  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  if (!authLoading && user) {
    return <Navigate to={user.onboarding_completed ? '/dashboard' : '/onboarding'} replace />
  }

  const fromState = location.state as { from?: string } | null
  const isRegister = mode === 'register'

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)

    const trimmedEmail = email.trim()
    if (!trimmedEmail || !trimmedEmail.includes('@') || !trimmedEmail.includes('.')) {
      setError('Please enter a valid email address.')
      return
    }
    if (isRegister && fullName.trim().length < 2) {
      setError('Please enter your full name (at least 2 characters).')
      return
    }
    if (isRegister && password.length < 8) {
      setError('Password must be at least 8 characters long.')
      return
    }

    setSubmitting(true)
    try {
      if (isRegister) {
        const created = await register(trimmedEmail, fullName.trim(), password)
        const firstName = created.full_name.split(/\s+/)[0] || 'there'
        toast.success(`Welcome to ResAi, ${firstName}! Let's set up your workspace.`)
        navigate('/onboarding', { replace: true })
      } else {
        const signedIn = await login(trimmedEmail, password)
        const firstName = signedIn.full_name.split(/\s+/)[0] || 'back'
        toast.success(`Welcome back, ${firstName}!`)
        if (!signedIn.onboarding_completed) {
          navigate('/onboarding', { replace: true })
        } else {
          const dest = fromState?.from && fromState.from !== '/login' && fromState.from !== '/register'
            ? fromState.from
            : '/dashboard'
          navigate(dest, { replace: true })
        }
      }
    } catch (err: any) {
      const msg = err?.message || 'Unable to connect to the server. Please try again.'
      setError(msg)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 flex flex-col">
      <header className="h-16 px-4 sm:px-6 flex items-center justify-between max-w-6xl w-full mx-auto">
        <Link to="/" className="flex items-center gap-2.5">
          <ResAiLogo size={32} />
          <div>
            <span className="font-bold text-base tracking-tight leading-none block">ResAi 2.0</span>
            <span className="text-[10px] text-slate-500 dark:text-slate-400">Resume Intelligence</span>
          </div>
        </Link>
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={toggleTheme}
            aria-label="Toggle color theme"
            className="p-2 rounded-lg text-slate-600 dark:text-slate-300 hover:bg-slate-200/70 dark:hover:bg-slate-800 transition-colors"
          >
            {theme === 'dark' ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          </button>
          <Link to="/analyze" className="text-xs font-medium text-slate-600 dark:text-slate-300 hover:text-brand-600">
            Continue as guest
          </Link>
        </div>
      </header>

      <main className="flex-1 flex items-center justify-center px-4 py-8">
        <div className="w-full max-w-4xl grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
          {/* Left value panel (desktop) */}
          <div className="hidden lg:block lg:col-span-6 space-y-6 pr-4">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-brand-50 dark:bg-brand-600/15 text-brand-700 dark:text-brand-300 border border-brand-200 dark:border-brand-700/40 text-xs font-semibold">
              <ShieldCheck className="w-3.5 h-3.5" /> Private by design · External AI off by default
            </div>
            <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white leading-tight">
              {isRegister
                ? 'Build a smarter career workflow in under a minute'
                : 'Pick up right where you left off'}
            </h1>
            <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
              Save resume versions, track score progress across job descriptions, discover matched roles, and prepare for interviews in one private workspace.
            </p>
            <ul className="space-y-3 text-sm text-slate-700 dark:text-slate-300">
              {[
                'Explainable ATS-style compatibility & semantic matching',
                'Skill-gap diagnostics backed by exact resume excerpts',
                'ATS-friendly Resume Editor with PDF & DOCX export',
                'Live job discovery ranked against your real resume',
              ].map((item) => (
                <li key={item} className="flex items-start gap-2.5">
                  <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400 shrink-0 mt-0.5" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>

          {/* Right auth card */}
          <div className="lg:col-span-6 w-full max-w-md mx-auto">
            <div className="card p-6 sm:p-8 space-y-6 shadow-sm">
              <div className="space-y-1">
                <h2 className="text-2xl font-bold tracking-tight">
                  {isRegister ? 'Create your account' : 'Sign in to ResAi'}
                </h2>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  {isRegister
                    ? 'Free workspace to save analyses, resume versions, and preferences.'
                    : 'Enter your email and password to access your dashboard.'}
                </p>
              </div>

              <div className="grid grid-cols-2 rounded-lg border border-slate-200 dark:border-slate-700 p-0.5 text-xs bg-slate-50 dark:bg-slate-950">
                <Link
                  to="/login"
                  className={`py-2 rounded-md font-medium text-center transition ${
                    !isRegister
                      ? 'bg-white dark:bg-slate-800 text-slate-900 dark:text-white shadow-sm'
                      : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
                  }`}
                >
                  Sign In
                </Link>
                <Link
                  to="/register"
                  className={`py-2 rounded-md font-medium text-center transition ${
                    isRegister
                      ? 'bg-white dark:bg-slate-800 text-slate-900 dark:text-white shadow-sm'
                      : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
                  }`}
                >
                  Create Account
                </Link>
              </div>

              <form onSubmit={handleSubmit} className="space-y-4" noValidate>
                {isRegister && (
                  <div>
                    <label htmlFor="auth-full-name" className="label-text">Full Name</label>
                    <input
                      id="auth-full-name"
                      type="text"
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                      placeholder="e.g., Priya Nair"
                      autoComplete="name"
                      className="input-field"
                      required
                    />
                  </div>
                )}

                <div>
                  <label htmlFor="auth-email" className="label-text">Email Address</label>
                  <input
                    id="auth-email"
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="you@example.com"
                    autoComplete="email"
                    className="input-field"
                    required
                  />
                </div>

                <div>
                  <label htmlFor="auth-password" className="label-text">Password</label>
                  <div className="relative">
                    <input
                      id="auth-password"
                      type={showPassword ? 'text' : 'password'}
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder={isRegister ? 'At least 8 characters' : 'Enter your password'}
                      autoComplete={isRegister ? 'new-password' : 'current-password'}
                      minLength={isRegister ? 8 : 1}
                      className="input-field pr-10"
                      required
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword((v) => !v)}
                      aria-label={showPassword ? 'Hide password' : 'Show password'}
                      className="absolute right-2.5 top-1/2 -translate-y-1/2 p-1 rounded text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
                    >
                      {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                    </button>
                  </div>
                  {isRegister && (
                    <p className="text-[11px] text-slate-400 mt-1">Minimum 8 characters. Stored securely with bcrypt hashing.</p>
                  )}
                </div>

                {error && (
                  <div
                    role="alert"
                    className="rounded-lg border border-rose-200 dark:border-rose-800 bg-rose-50 dark:bg-rose-950/30 px-3.5 py-2.5 text-xs text-rose-700 dark:text-rose-300"
                  >
                    {error}
                  </div>
                )}

                <button type="submit" disabled={submitting} className="btn-primary w-full py-2.5">
                  {submitting ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      {isRegister ? 'Creating account...' : 'Signing in...'}
                    </>
                  ) : (
                    <>
                      {isRegister ? 'Create Account & Continue' : 'Sign In'}
                      <ArrowRight className="w-4 h-4" />
                    </>
                  )}
                </button>
              </form>

              <p className="text-center text-xs text-slate-500">
                {isRegister ? (
                  <>
                    Already have an account?{' '}
                    <Link to="/login" className="font-semibold text-brand-600 hover:underline">
                      Sign in
                    </Link>
                  </>
                ) : (
                  <>
                    New to ResAi?{' '}
                    <Link to="/register" className="font-semibold text-brand-600 hover:underline">
                      Create an account
                    </Link>
                  </>
                )}
              </p>
            </div>
          </div>
        </div>
      </main>
    </div>
  )
}
