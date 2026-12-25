import React, { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { api, getToken, setToken } from '../lib/api'
import { CareerPreferences, User } from '../lib/types'

export const AUTH_RESET_EVENT = 'resai:auth-changed'

interface AuthCtx {
  user: User | null
  loading: boolean
  aiConsent: boolean
  setAiConsent: (v: boolean) => Promise<void>
  login: (email: string, password: string) => Promise<User>
  register: (email: string, fullName: string, password: string) => Promise<User>
  completeOnboarding: (payload: {
    completed?: boolean
    skipped?: boolean
    career_preferences?: CareerPreferences
    ai_consent?: boolean
  }) => Promise<User>
  updateUserLocal: (u: User) => void
  logout: () => void
  refreshUser: () => Promise<void>
}

const AuthContext = createContext<AuthCtx | null>(null)

function emitAuthReset(userId: string | null) {
  window.dispatchEvent(new CustomEvent(AUTH_RESET_EVENT, { detail: { userId } }))
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)
  const [aiConsent, setAiConsentState] = useState<boolean>(() => {
    // Only read local guest preference when no authenticated token is present
    if (getToken()) return false
    return localStorage.getItem('resai_ai_consent') === 'true'
  })

  const refreshUser = useCallback(async () => {
    if (!getToken()) {
      setUser(null)
      setLoading(false)
      return
    }
    try {
      const res = await api.me()
      setUser(res.user)
      setAiConsentState(Boolean(res.user.ai_consent))
    } catch {
      setToken(null)
      localStorage.removeItem('resai_ai_consent')
      setUser(null)
      setAiConsentState(false)
      emitAuthReset(null)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    refreshUser()
  }, [refreshUser])

  const setAiConsent = async (v: boolean) => {
    const prev = aiConsent
    setAiConsentState(v)
    if (user) {
      try {
        const r = await api.updateSettings({ ai_consent: v })
        setUser(r.user)
        setAiConsentState(Boolean(r.user.ai_consent))
      } catch (err) {
        setAiConsentState(prev)
        throw err
      }
    } else {
      localStorage.setItem('resai_ai_consent', String(v))
    }
  }

  const login = async (email: string, password: string): Promise<User> => {
    const res = await api.login(email, password)
    setToken(res.access_token)
    localStorage.removeItem('resai_ai_consent')
    setUser(res.user)
    setAiConsentState(Boolean(res.user.ai_consent))
    emitAuthReset(res.user.id)
    return res.user
  }

  const register = async (email: string, fullName: string, password: string): Promise<User> => {
    const res = await api.register(email, fullName, password)
    setToken(res.access_token)
    localStorage.removeItem('resai_ai_consent')
    setUser(res.user)
    setAiConsentState(Boolean(res.user.ai_consent))
    emitAuthReset(res.user.id)
    return res.user
  }

  const completeOnboarding = async (payload: {
    completed?: boolean
    skipped?: boolean
    career_preferences?: CareerPreferences
    ai_consent?: boolean
  }): Promise<User> => {
    const res = await api.completeOnboarding(payload)
    setUser(res.user)
    setAiConsentState(Boolean(res.user.ai_consent))
    return res.user
  }

  const logout = () => {
    if (getToken()) {
      // Best-effort server-side JTI revocation before dropping local token
      api.logout().catch(() => {})
    }
    setToken(null)
    localStorage.removeItem('resai_ai_consent')
    setUser(null)
    setAiConsentState(false)
    emitAuthReset(null)
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        aiConsent,
        setAiConsent,
        login,
        register,
        completeOnboarding,
        updateUserLocal: setUser,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
