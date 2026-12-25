import React, { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { AnalysisResponse, OptimizerSuggestion } from '../lib/types'
import { AUTH_RESET_EVENT, useAuth } from './AuthContext'

interface AnalysisCtx {
  currentAnalysis: AnalysisResponse | null
  setCurrentAnalysis: (a: AnalysisResponse | null) => void
  lastJdText: string
  setLastJdText: (s: string) => void
  customWeights: Record<string, number>
  setCustomWeights: (w: Record<string, number>) => void
  acceptedSuggestions: OptimizerSuggestion[]
  addAcceptedSuggestion: (s: OptimizerSuggestion) => void
  clearAcceptedSuggestions: () => void
  resetWorkspace: () => void
}

const DEFAULT_WEIGHTS: Record<string, number> = {
  semantic_similarity: 0.30,
  technical_skills: 0.30,
  experience_relevance: 0.15,
  project_relevance: 0.10,
  keyword_matching: 0.10,
  resume_structure: 0.05,
}

const AnalysisContext = createContext<AnalysisCtx | null>(null)

export function AnalysisProvider({ children }: { children: React.ReactNode }) {
  const { user } = useAuth()
  const [currentAnalysis, setCurrentAnalysis] = useState<AnalysisResponse | null>(null)
  const [lastJdText, setLastJdText] = useState<string>('')
  const [acceptedSuggestions, setAcceptedSuggestions] = useState<OptimizerSuggestion[]>([])
  const [customWeights, setCustomWeights] = useState<Record<string, number>>(() => {
    try {
      const saved = localStorage.getItem('resai_weights')
      return saved ? JSON.parse(saved) : DEFAULT_WEIGHTS
    } catch {
      return DEFAULT_WEIGHTS
    }
  })

  const resetWorkspace = useCallback(() => {
    setCurrentAnalysis(null)
    setLastJdText('')
    setAcceptedSuggestions([])
  }, [])

  // Clear stale user-specific state whenever auth identity changes (logout / login / register)
  useEffect(() => {
    const handler = () => resetWorkspace()
    window.addEventListener(AUTH_RESET_EVENT, handler)
    return () => window.removeEventListener(AUTH_RESET_EVENT, handler)
  }, [resetWorkspace])

  // Sync preferred weights from authenticated user profile when available
  useEffect(() => {
    if (user?.preferred_weights && Object.keys(user.preferred_weights).length > 0) {
      setCustomWeights({ ...DEFAULT_WEIGHTS, ...user.preferred_weights })
    }
  }, [user?.id])

  const updateWeights = (w: Record<string, number>) => {
    setCustomWeights(w)
    localStorage.setItem('resai_weights', JSON.stringify(w))
  }

  const addAcceptedSuggestion = (s: OptimizerSuggestion) => {
    setAcceptedSuggestions((prev) => {
      const exists = prev.some((p) => p.id === s.id)
      return exists ? prev.map((p) => (p.id === s.id ? s : p)) : [...prev, s]
    })
  }

  return (
    <AnalysisContext.Provider
      value={{
        currentAnalysis,
        setCurrentAnalysis,
        lastJdText,
        setLastJdText,
        customWeights,
        setCustomWeights: updateWeights,
        acceptedSuggestions,
        addAcceptedSuggestion,
        clearAcceptedSuggestions: () => setAcceptedSuggestions([]),
        resetWorkspace,
      }}
    >
      {children}
    </AnalysisContext.Provider>
  )
}

export function useAnalysis() {
  const ctx = useContext(AnalysisContext)
  if (!ctx) throw new Error('useAnalysis must be used inside AnalysisProvider')
  return ctx
}
