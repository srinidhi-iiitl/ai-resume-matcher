import React, { useEffect, useRef, useState } from 'react'
import { AlertTriangle, Loader2, X } from 'lucide-react'

interface ConfirmModalProps {
  open: boolean
  title: string
  description: string
  details?: string[]
  confirmLabel?: string
  cancelLabel?: string
  variant?: 'danger' | 'primary'
  requirePhrase?: string
  requirePassword?: boolean
  loading?: boolean
  error?: string | null
  onClose: () => void
  onConfirm: (password?: string) => void
}

function ConfirmModalBody({
  title,
  description,
  details,
  confirmLabel = 'Confirm',
  cancelLabel = 'Cancel',
  variant = 'danger',
  requirePhrase,
  requirePassword = false,
  loading = false,
  error = null,
  onClose,
  onConfirm,
}: Omit<ConfirmModalProps, 'open'>) {
  const [phrase, setPhrase] = useState('')
  const [password, setPassword] = useState('')
  const initialRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    initialRef.current?.focus()
  }, [])

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && !loading) onClose()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [loading, onClose])

  const phraseOk = !requirePhrase || phrase.trim() === requirePhrase
  const passOk = !requirePassword || password.length > 0
  const canSubmit = phraseOk && passOk && !loading

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!canSubmit) return
    onConfirm(requirePassword ? password : undefined)
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="confirm-modal-title"
    >
      <div className="fixed inset-0 bg-slate-950/60 backdrop-blur-[2px]" onClick={() => !loading && onClose()} />
      <form
        onSubmit={handleSubmit}
        className="relative z-10 w-full max-w-md rounded-2xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 shadow-2xl p-6 space-y-4"
      >
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-start gap-3">
            <div
              className={`w-10 h-10 rounded-xl flex items-center justify-center shrink-0 ${
                variant === 'danger'
                  ? 'bg-rose-100 text-rose-600 dark:bg-rose-950/60 dark:text-rose-400'
                  : 'bg-brand-100 text-brand-600 dark:bg-brand-950/60 dark:text-brand-400'
              }`}
            >
              <AlertTriangle className="w-5 h-5" />
            </div>
            <div>
              <h2 id="confirm-modal-title" className="text-base font-bold leading-snug">
                {title}
              </h2>
              <p className="text-xs text-slate-600 dark:text-slate-400 mt-1 leading-relaxed">{description}</p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            disabled={loading}
            aria-label="Close dialog"
            className="p-1 rounded-lg text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {details && details.length > 0 && (
          <ul className="text-xs text-slate-600 dark:text-slate-300 bg-slate-50 dark:bg-slate-800/60 rounded-xl p-3.5 space-y-1 list-disc list-inside">
            {details.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        )}

        {requirePhrase && (
          <div>
            <label htmlFor="confirm-phrase" className="label-text">
              Type <span className="font-mono font-bold text-rose-600 dark:text-rose-400">{requirePhrase}</span> to confirm
            </label>
            <input
              ref={initialRef}
              id="confirm-phrase"
              value={phrase}
              onChange={(e) => setPhrase(e.target.value)}
              autoComplete="off"
              className="input-field font-mono"
              placeholder={requirePhrase}
            />
          </div>
        )}

        {requirePassword && (
          <div>
            <label htmlFor="confirm-password" className="label-text">
              Enter your current password to verify your identity
            </label>
            <input
              ref={!requirePhrase ? initialRef : undefined}
              id="confirm-password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              className="input-field"
              placeholder="Current password"
              required
            />
          </div>
        )}

        {error && (
          <div role="alert" className="rounded-lg border border-rose-200 dark:border-rose-800 bg-rose-50 dark:bg-rose-950/30 px-3 py-2 text-xs text-rose-700 dark:text-rose-300">
            {error}
          </div>
        )}

        <div className="flex items-center justify-end gap-2.5 pt-2">
          <button type="button" onClick={onClose} disabled={loading} className="btn-secondary text-xs py-2 px-4">
            {cancelLabel}
          </button>
          <button
            type="submit"
            disabled={!canSubmit}
            className={`inline-flex items-center justify-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold text-white transition disabled:opacity-50 disabled:cursor-not-allowed focus:outline-none focus:ring-2 focus:ring-offset-2 ${
              variant === 'danger'
                ? 'bg-rose-600 hover:bg-rose-700 focus:ring-rose-500'
                : 'bg-brand-600 hover:bg-brand-700 focus:ring-brand-500'
            }`}
          >
            {loading && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
            {confirmLabel}
          </button>
        </div>
      </form>
    </div>
  )
}

export function ConfirmModal({ open, ...props }: ConfirmModalProps) {
  if (!open) return null
  return <ConfirmModalBody {...props} />
}
