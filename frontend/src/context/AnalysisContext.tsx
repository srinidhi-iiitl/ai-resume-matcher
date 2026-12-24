import React, { createContext, useContext, useState } from 'react'
import { AnalysisResponse, OptimizerSuggestion } from '../lib/types'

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
