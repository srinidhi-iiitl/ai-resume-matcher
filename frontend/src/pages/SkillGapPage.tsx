import React from 'react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from 'recharts'
import { AlertCircle, ArrowRightLeft, CheckCircle2, ShieldOff, Target } from 'lucide-react'
import { useAnalysis } from '../context/AnalysisContext'
import { EmptyState } from '../components/EmptyState'
import { SkillBadge } from '../components/SkillBadge'

export function SkillGapPage() {
  const { currentAnalysis } = useAnalysis()

  if (!currentAnalysis) {
    return (
      <EmptyState
        icon={<Target className="w-6 h-6" />}
        title="No skill-gap analysis yet"
        description="Run a resume analysis first to inspect matched skills, missing required vs preferred skills, transferable context, and learning priorities."
        actionLabel="Analyze a Resume"
        actionTo="/analyze"
      />
    )
  }

  const sg = currentAnalysis.match.skill_gap

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Skill-Gap Analysis</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
          Context-aware skill extraction with alias recognition, boundary-safe regex (C++, C#, .NET, Node.js), and negation safety.
        </p>
      </div>

      {/* Category coverage bar chart */}
      {sg.category_breakdown.length > 0 && (
        <div className="card p-5">
          <h2 className="text-sm font-semibold mb-4">Domain Coverage by Skill Category</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={sg.category_breakdown} layout="vertical" margin={{ left: 10, right: 16 }}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                <XAxis type="number" domain={[0, 100]} unit="%" tick={{ fontSize: 11, fill: '#64748b' }} />
                <YAxis type="category" dataKey="label" width={175} tick={{ fontSize: 11, fill: '#64748b' }} />
                <Tooltip contentStyle={{ borderRadius: 8, fontSize: 12, border: '1px solid #cbd5e1' }} />
                <Bar dataKey="coverage_percent" name="Coverage %" fill="#2563eb" radius={[0, 4, 4, 0]} isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Skill buckets */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        <div className="card p-5 space-y-3">
          <div className="flex items-center gap-2 text-emerald-600 font-semibold text-sm">
            <CheckCircle2 className="w-4 h-4" /> Matched Skills ({sg.matched_skills.length})
          </div>
          <div className="space-y-2 max-h-96 overflow-y-auto pr-1">
            {sg.matched_skills.map((s) => (
              <div key={s.canonical} className="p-2.5 rounded-lg bg-emerald-50/50 dark:bg-emerald-950/20 border border-emerald-100 dark:border-emerald-900/50">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold">{s.display_name}</span>
                  <span className="text-[10px] uppercase text-emerald-700 dark:text-emerald-300">{s.importance}</span>
                </div>
                {s.resume_evidence?.[0] && (
                  <p className="text-[11px] text-slate-500 mt-1 line-clamp-2">"{s.resume_evidence[0]}"</p>
                )}
              </div>
            ))}
          </div>
        </div>

        <div className="card p-5 space-y-3">
          <div className="flex items-center gap-2 text-rose-600 font-semibold text-sm">
            <AlertCircle className="w-4 h-4" /> Missing Required ({sg.missing_required_skills.length})
          </div>
          <div className="space-y-2 max-h-96 overflow-y-auto pr-1">
            {sg.missing_required_skills.map((s) => (
              <div key={s.canonical} className="p-2.5 rounded-lg bg-rose-50/50 dark:bg-rose-950/20 border border-rose-100 dark:border-rose-900/50">
                <div className="text-xs font-semibold">{s.display_name}</div>
                <div className="text-[11px] text-slate-500">{s.category_label}</div>
                {s.learning_tip && <p className="text-[11px] text-slate-600 dark:text-slate-300 mt-1">{s.learning_tip}</p>}
              </div>
            ))}
            {sg.missing_required_skills.length === 0 && (
              <p className="text-xs text-slate-500">None missing! Every detected required technical skill is confirmed.</p>
            )}
          </div>
        </div>

        <div className="card p-5 space-y-3">
          <div className="flex items-center gap-2 text-amber-600 font-semibold text-sm">
            <Target className="w-4 h-4" /> Missing Preferred ({sg.missing_preferred_skills.length})
          </div>
          <div className="space-y-2 max-h-96 overflow-y-auto pr-1">
            {sg.missing_preferred_skills.map((s) => (
              <div key={s.canonical} className="p-2.5 rounded-lg bg-amber-50/50 dark:bg-amber-950/20 border border-amber-100 dark:border-amber-900/50">
                <div className="text-xs font-semibold">{s.display_name}</div>
                <div className="text-[11px] text-slate-500">{s.category_label}</div>
                {s.learning_tip && <p className="text-[11px] text-slate-600 dark:text-slate-300 mt-1">{s.learning_tip}</p>}
              </div>
            ))}
            {sg.missing_preferred_skills.length === 0 && (
              <p className="text-xs text-slate-500">No missing preferred skills detected.</p>
            )}
          </div>
        </div>
      </div>

      {/* Transferable + Negated */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="card p-5 space-y-3">
          <div className="flex items-center gap-2 text-sky-600 font-semibold text-sm">
            <ArrowRightLeft className="w-4 h-4" /> Related / Transferable Skills (Not Counted as Matched)
          </div>
          <div className="space-y-2">
            {sg.related_transferable_skills.map((item) => (
              <div key={item.missing_canonical} className="p-3 rounded-lg bg-sky-50/50 dark:bg-sky-950/20 border border-sky-100 dark:border-sky-900/50 text-xs">
                <div className="font-semibold">
                  {item.missing_skill}{' '}
                  <span className="font-normal text-slate-500">← adjacent to {item.related_resume_skills.join(', ')}</span>
                </div>
                <p className="text-[11px] text-slate-500 mt-0.5">{item.note}</p>
              </div>
            ))}
            {sg.related_transferable_skills.length === 0 && (
              <p className="text-xs text-slate-500">No adjacent transferable bridges identified for missing skills.</p>
            )}
          </div>
        </div>

        <div className="card p-5 space-y-3">
          <div className="flex items-center gap-2 text-purple-600 font-semibold text-sm">
            <ShieldOff className="w-4 h-4" /> Negated Mentions Detected (Excluded from Matches)
          </div>
          {sg.negated_resume_skills.length > 0 ? (
            <div className="space-y-2">
              {sg.negated_resume_skills.map((n) => (
                <div key={n.canonical} className="p-3 rounded-lg bg-purple-50/50 dark:bg-purple-950/20 border border-purple-100 dark:border-purple-900/50 text-xs space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <SkillBadge label={n.display_name} variant="negated" />
                    {n.contradictory && (
                      <span className="text-[10px] font-bold uppercase px-1.5 py-0.5 rounded bg-amber-100 text-amber-800 dark:bg-amber-900/50 dark:text-amber-200">
                        Contradictory — excluded from matches
                      </span>
                    )}
                  </div>
                  {n.contradictory ? (
                    <div className="text-[11px] text-slate-600 dark:text-slate-300 space-y-0.5 pt-0.5">
                      {n.negated_evidence?.[0] && (
                        <p><strong className="text-rose-600 dark:text-rose-400">Denied:</strong> "{n.negated_evidence[0]}"</p>
                      )}
                      {n.positive_evidence?.[0] && (
                        <p><strong className="text-amber-600 dark:text-amber-400">Mentioned:</strong> "{n.positive_evidence[0]}"</p>
                      )}
                    </div>
                  ) : (
                    <p className="text-[11px] text-slate-500 mt-1">"{n.evidence[0]}"</p>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-slate-500">No negated skill statements (e.g., "no experience with Docker") were found in your resume.</p>
          )}
        </div>
      </div>

      {/* Priority learning table */}
      {sg.improvement_priorities.length > 0 && (
        <div className="card p-5">
          <h2 className="text-sm font-semibold mb-3">Prioritized Learning Recommendations</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="text-[11px] uppercase text-slate-500 border-b border-slate-200 dark:border-slate-800">
                <tr>
                  <th className="py-2 pr-3">Skill</th>
                  <th className="py-2 pr-3">Category</th>
                  <th className="py-2 pr-3">Priority</th>
                  <th className="py-2">Recommended Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                {sg.improvement_priorities.map((p, idx) => (
                  <tr key={idx}>
                    <td className="py-2.5 pr-3 font-semibold">{p.skill}</td>
                    <td className="py-2.5 pr-3 text-slate-500">{p.category}</td>
                    <td className="py-2.5 pr-3">
                      <SkillBadge
                        label={p.priority}
                        variant={p.priority === 'high' ? 'missing_req' : p.priority === 'medium' ? 'missing_pref' : 'neutral'}
                      />
                    </td>
                    <td className="py-2.5 text-slate-600 dark:text-slate-300">{p.recommendation}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
