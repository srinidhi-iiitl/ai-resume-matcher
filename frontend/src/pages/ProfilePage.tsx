import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Download, Eye, EyeOff, KeyRound, Loader2, LogOut, Save, ShieldCheck, Trash2, User as UserIcon } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { api, setToken } from '../lib/api'
import { ConfirmModal } from '../components/ConfirmModal'

export function ProfilePage() {
  const { user, logout, aiConsent, setAiConsent, updateUserLocal } = useAuth()
  const toast = useToast()
  const navigate = useNavigate()

  const [displayName, setDisplayName] = useState(user?.full_name || '')
  const [savingName, setSavingName] = useState(false)

  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [showPasswords, setShowPasswords] = useState(false)
  const [savingPassword, setSavingPassword] = useState(false)
  const [passwordError, setPasswordError] = useState<string | null>(null)

  const [exporting, setExporting] = useState(false)
  const [updatingConsent, setUpdatingConsent] = useState(false)

  const [deleteOpen, setDeleteOpen] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [deleteError, setDeleteError] = useState<string | null>(null)

  useEffect(() => {
    if (user?.full_name) setDisplayName(user.full_name)
  }, [user?.full_name])

  if (!user) return null

  const initials = user.full_name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase() || '')
    .join('')

  const handleSaveName = async (e: React.FormEvent) => {
    e.preventDefault()
    const trimmed = displayName.trim()
    if (trimmed.length < 2) {
      toast.error('Display name must be at least 2 characters.')
      return
    }
    setSavingName(true)
    try {
      const res = await api.updateSettings({ full_name: trimmed })
      updateUserLocal(res.user)
      toast.success('Display name updated.')
    } catch (err: any) {
      toast.error(err?.message || 'Could not update display name.')
    } finally {
      setSavingName(false)
    }
  }

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault()
    setPasswordError(null)
    if (newPassword.length < 8) {
      setPasswordError('New password must be at least 8 characters long.')
      return
    }
    if (newPassword !== confirmPassword) {
      setPasswordError('New password and confirmation do not match.')
      return
    }
    if (newPassword === currentPassword) {
      setPasswordError('New password must be different from your current password.')
      return
    }

    setSavingPassword(true)
    try {
      const res = await api.changePassword(currentPassword, newPassword)
      if (res.access_token) setToken(res.access_token)
      setCurrentPassword('')
      setNewPassword('')
      setConfirmPassword('')
      toast.success('Password updated successfully. Earlier sessions have been signed out.')
    } catch (err: any) {
      setPasswordError(err?.message || 'Failed to update password.')
    } finally {
      setSavingPassword(false)
    }
  }

  const handleToggleConsent = async () => {
    setUpdatingConsent(true)
    const next = !aiConsent
    try {
      await setAiConsent(next)
      toast.success(
        next
          ? 'External Gemini AI consent enabled.'
          : 'External Gemini AI consent revoked. Future requests will use local fallback.',
      )
    } catch (err: any) {
      toast.error(err?.message || 'Could not update AI consent preference.')
    } finally {
      setUpdatingConsent(false)
    }
  }

  const handleExport = async () => {
    setExporting(true)
    try {
      await api.exportPersonalData()
      toast.success('Your personal data export has downloaded.')
    } catch (err: any) {
      toast.error(err?.message || 'Failed to export personal data.')
    } finally {
      setExporting(false)
    }
  }

  const handleDeleteAccount = async (password?: string) => {
    if (!password) {
      setDeleteError('Please enter your current password.')
      return
    }
    setDeleteError(null)
    setDeleting(true)
    try {
      await api.deleteAllData(password)
      setDeleteOpen(false)
      logout()
      toast.success('Your account and all stored data have been permanently deleted.')
      navigate('/', { replace: true })
    } catch (err: any) {
      setDeleteError(err?.message || 'Could not delete account. Please verify your password.')
    } finally {
      setDeleting(false)
    }
  }

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Profile & Privacy</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
          Manage your profile, account security, external AI consent, and personal data rights.
        </p>
      </div>

      {/* Personal Information */}
      <section className="card p-6 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <div className="w-12 h-12 rounded-full bg-brand-600 text-white flex items-center justify-center font-bold text-base shrink-0">
              {initials || <UserIcon className="w-5 h-5" />}
            </div>
            <div>
              <h2 className="font-semibold text-base">Personal Information</h2>
              <p className="text-xs text-slate-500">
                {user.created_at
                  ? `Member since ${new Date(user.created_at).toLocaleDateString()}`
                  : 'Registered ResAi account'}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => {
              logout()
              toast.info('You have been signed out.')
              navigate('/', { replace: true })
            }}
            className="btn-secondary text-xs py-1.5 px-3"
          >
            <LogOut className="w-3.5 h-3.5" /> Sign Out
          </button>
        </div>

        <form onSubmit={handleSaveName} className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2 border-t border-slate-100 dark:border-slate-800">
          <div>
            <label htmlFor="profile-name" className="label-text">Display Name</label>
            <input
              id="profile-name"
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              className="input-field"
              minLength={2}
              maxLength={120}
              required
            />
          </div>
          <div>
            <label htmlFor="profile-email" className="label-text">Email Address</label>
            <input
              id="profile-email"
              value={user.email}
              readOnly
              className="input-field bg-slate-50 dark:bg-slate-800/60 text-slate-500 cursor-not-allowed"
            />
          </div>
          <div className="sm:col-span-2 flex justify-end">
            <button
              type="submit"
              disabled={savingName || displayName.trim() === user.full_name}
              className="btn-primary text-xs py-2 px-4"
            >
              {savingName ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Save className="w-3.5 h-3.5" />}
              Save Changes
            </button>
          </div>
        </form>
      </section>

      {/* Account Security */}
      <section className="card p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="font-semibold text-base flex items-center gap-2">
            <KeyRound className="w-4 h-4 text-brand-600" /> Account Security
          </h2>
          <button
            type="button"
            onClick={() => setShowPasswords((v) => !v)}
            className="text-xs text-slate-500 hover:text-slate-800 dark:hover:text-slate-200 inline-flex items-center gap-1"
          >
            {showPasswords ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
            {showPasswords ? 'Hide' : 'Show'}
          </button>
        </div>

        <form onSubmit={handleChangePassword} className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label htmlFor="sec-current" className="label-text">Current Password</label>
            <input
              id="sec-current"
              type={showPasswords ? 'text' : 'password'}
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              autoComplete="current-password"
              className="input-field"
              required
            />
          </div>
          <div>
            <label htmlFor="sec-new" className="label-text">New Password</label>
            <input
              id="sec-new"
              type={showPasswords ? 'text' : 'password'}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              autoComplete="new-password"
              minLength={8}
              className="input-field"
              required
            />
          </div>
          <div>
            <label htmlFor="sec-confirm" className="label-text">Confirm New Password</label>
            <input
              id="sec-confirm"
              type={showPasswords ? 'text' : 'password'}
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              autoComplete="new-password"
              minLength={8}
              className="input-field"
              required
            />
          </div>

          {passwordError && (
            <div role="alert" className="sm:col-span-3 rounded-lg border border-rose-200 dark:border-rose-800 bg-rose-50 dark:bg-rose-950/30 px-3 py-2 text-xs text-rose-700 dark:text-rose-300">
              {passwordError}
            </div>
          )}

          <div className="sm:col-span-3 flex justify-end">
            <button type="submit" disabled={savingPassword} className="btn-secondary text-xs py-2 px-4">
              {savingPassword ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <KeyRound className="w-3.5 h-3.5" />}
              Update Password
            </button>
          </div>
        </form>
      </section>

      {/* AI Privacy Preferences */}
      <section className="card p-6 space-y-3">
        <div className="flex items-start justify-between gap-4">
          <div className="space-y-1">
            <h2 className="font-semibold text-base flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-emerald-600 dark:text-emerald-400" /> AI Privacy Preferences
            </h2>
            <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed max-w-xl">
              ResAi never sends your resume text to external AI services (Google Gemini) unless consent is enabled here. Consent is enforced on the backend — revoking it immediately blocks external Gemini processing and falls back to local deterministic analysis.
            </p>
          </div>
          <button
            type="button"
            role="switch"
            aria-checked={aiConsent}
            aria-label="Toggle external AI consent"
            disabled={updatingConsent}
            onClick={handleToggleConsent}
            className={`relative inline-flex h-6 w-11 shrink-0 items-center rounded-full transition-colors focus:outline-none focus:ring-2 focus:ring-brand-500 focus:ring-offset-2 disabled:opacity-60 ${
              aiConsent ? 'bg-brand-600' : 'bg-slate-300 dark:bg-slate-600'
            }`}
          >
            <span
              className={`inline-block h-4 w-4 transform rounded-full bg-white shadow transition-transform ${
                aiConsent ? 'translate-x-6' : 'translate-x-1'
              }`}
            />
          </button>
        </div>
        <p className="text-[11px] font-medium text-slate-500">
          Status: <strong className={aiConsent ? 'text-emerald-600 dark:text-emerald-400' : ''}>{aiConsent ? 'Enabled (sanitized excerpts only)' : 'Disabled (local processing only)'}</strong>
        </p>
      </section>

      {/* Personal Data Export */}
      <section className="card p-6 flex flex-wrap items-center justify-between gap-4">
        <div className="space-y-1 max-w-md">
          <h2 className="font-semibold text-base">Export Personal Data</h2>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Download a JSON archive of your profile, resumes, analyses, saved job descriptions, interview sessions, and cover letters. Password hashes are excluded.
          </p>
        </div>
        <button type="button" onClick={handleExport} disabled={exporting} className="btn-secondary text-xs py-2 px-4">
          {exporting ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Download className="w-3.5 h-3.5" />}
          Export My Data (JSON)
        </button>
      </section>

      {/* Danger Zone */}
      <section className="card p-6 border-rose-200 dark:border-rose-900/70 space-y-3">
        <h2 className="font-semibold text-base text-rose-600 dark:text-rose-400">Danger Zone</h2>
        <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
          Permanently delete your ResAi account along with every uploaded resume, analysis record, saved job description, interview session, and generated cover letter. This action cannot be undone.
        </p>
        <div className="pt-1">
          <button
            type="button"
            onClick={() => {
              setDeleteError(null)
              setDeleteOpen(true)
            }}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-rose-600 hover:bg-rose-700 text-white text-xs font-semibold transition focus:outline-none focus:ring-2 focus:ring-rose-500 focus:ring-offset-2"
          >
            <Trash2 className="w-3.5 h-3.5" /> Permanently Delete Account
          </button>
        </div>
      </section>

      <ConfirmModal
        open={deleteOpen}
        title="Permanently delete your account?"
        description="This immediately and irreversibly deletes your account and all data linked to it."
        details={[
          'Your user profile and saved preferences',
          'All uploaded resumes and version history',
          'All analysis reports and skill-gap records',
          'All saved job descriptions, interview sessions, and cover letters',
        ]}
        confirmLabel="Delete My Account Forever"
        requirePhrase="DELETE"
        requirePassword
        loading={deleting}
        error={deleteError}
        onClose={() => setDeleteOpen(false)}
        onConfirm={handleDeleteAccount}
      />
    </div>
  )
}
