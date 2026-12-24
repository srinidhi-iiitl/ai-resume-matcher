import React from 'react'

type Variant = 'matched' | 'missing_req' | 'missing_pref' | 'transferable' | 'negated' | 'neutral'

const STYLES: Record<Variant, string> = {
  matched: 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/40 dark:text-emerald-300 dark:border-emerald-800/60',
  missing_req: 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-950/40 dark:text-rose-300 dark:border-rose-800/60',
  missing_pref: 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-950/40 dark:text-amber-300 dark:border-amber-800/60',
  transferable: 'bg-sky-50 text-sky-700 border-sky-200 dark:bg-sky-950/40 dark:text-sky-300 dark:border-sky-800/60',
  negated: 'bg-purple-50 text-purple-700 border-purple-200 dark:bg-purple-950/40 dark:text-purple-300 dark:border-purple-800/60',
  neutral: 'bg-slate-100 text-slate-700 border-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700',
}

export function SkillBadge({ label, variant = 'neutral', title }: { label: string; variant?: Variant; title?: string }) {
  return (
    <span
      title={title}
      className={`inline-flex items-center px-2.5 py-1 rounded-md border text-xs font-medium ${STYLES[variant]}`}
    >
      {label}
    </span>
  )
}
