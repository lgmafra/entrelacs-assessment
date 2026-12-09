import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'

import { ApiError, api } from './api'
import type { User } from './types'

type AuthStatus = 'loading' | 'ready' | 'error'

type AuthContextValue = {
  user: User | null
  status: AuthStatus
  error: string | null
  login: (email: string, password: string) => Promise<User>
  logout: () => Promise<void>
  reload: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [status, setStatus] = useState<AuthStatus>('loading')
  const [error, setError] = useState<string | null>(null)

  const reload = useCallback(() => {
    return api<User>('/api/auth/me')
      .then((next) => {
        setUser(next)
        setStatus('ready')
        setError(null)
      })
      .catch((caught: unknown) => {
        if (caught instanceof ApiError && caught.status === 401) {
          setUser(null)
          setStatus('ready')
          setError(null)
          return
        }
        setUser(null)
        setStatus('error')
        setError(caught instanceof Error ? caught.message : 'Could not restore your session.')
      })
  }, [])

  useEffect(() => {
    let active = true
    void api<User>('/api/auth/me')
      .then((next) => {
        if (!active) {
          return
        }
        setUser(next)
        setStatus('ready')
        setError(null)
      })
      .catch((caught: unknown) => {
        if (!active) {
          return
        }
        if (caught instanceof ApiError && caught.status === 401) {
          setUser(null)
          setStatus('ready')
          setError(null)
          return
        }
        setUser(null)
        setStatus('error')
        setError(caught instanceof Error ? caught.message : 'Could not restore your session.')
      })
    return () => {
      active = false
    }
  }, [])

  const login = useCallback(async (email: string, password: string) => {
    const next = await api<User>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    })
    setUser(next)
    setStatus('ready')
    setError(null)
    return next
  }, [])

  const logout = useCallback(async () => {
    await api<void>('/api/auth/logout', { method: 'POST' })
    setUser(null)
    setStatus('ready')
  }, [])

  const value = useMemo(
    () => ({ user, status, error, login, logout, reload }),
    [user, status, error, login, logout, reload],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

// The provider and its hook live together so the context stays private to this module.
// oxlint-disable-next-line react/only-export-components
export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext)
  if (!value) {
    throw new Error('useAuth must be used within AuthProvider')
  }
  return value
}
