import React, { createContext, useContext, useEffect, useState } from 'react'
import { api, getToken, setToken } from '../lib/api'
import { User } from '../lib/types'

interface AuthCtx {
  user: User | null
  loading: boolean
  aiConsent: boolean
  setAiConsent: (v: boolean) => void
  login: (email: string, password: string) => Promise<void>
  register: (email: string, fullName: string, password: string) => Promise<void>
  logout: () => void
  refreshUser: () => Promise<void>
}

const AuthContext = createContext<AuthCtx | null>(null)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)
  const [aiConsent, setAiConsentState] = useState<boolean>(() => localStorage.getItem('resai_ai_consent') === 'true')

  const refreshUser = async () => {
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
      setUser(null)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    refreshUser()
  }, [])

  const setAiConsent = (v: boolean) => {
    setAiConsentState(v)
    localStorage.setItem('resai_ai_consent', String(v))
    if (user) {
      api.updateSettings({ ai_consent: v }).then((r) => setUser(r.user)).catch(() => {})
    }
  }

  const login = async (email: string, password: string) => {
    const res = await api.login(email, password)
    setToken(res.access_token)
    setUser(res.user)
    setAiConsentState(Boolean(res.user.ai_consent))
  }

  const register = async (email: string, fullName: string, password: string) => {
    const res = await api.register(email, fullName, password)
    setToken(res.access_token)
    setUser(res.user)
    setAiConsentState(Boolean(res.user.ai_consent))
  }

  const logout = () => {
    setToken(null)
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, loading, aiConsent, setAiConsent, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
