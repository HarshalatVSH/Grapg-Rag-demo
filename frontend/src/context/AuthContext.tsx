/**
 * Lightweight auth context that works in two modes:
 *  1. Dev mode (no VITE_CLERK_PUBLISHABLE_KEY) — simple username/password stored in sessionStorage
 *  2. Clerk mode — delegates to Clerk session; this context just mirrors the Clerk user
 */
import { createContext, useContext, useState, useEffect, ReactNode } from 'react'

export interface AuthUser {
  name: string
  email: string
  role: 'admin' | 'biller' | 'viewer'
}

interface AuthContextValue {
  user: AuthUser | null
  isLoaded: boolean
  signIn: (email: string, password: string) => Promise<void>
  signOut: () => void
}

const AuthContext = createContext<AuthContextValue | null>(null)

// Dev-mode hardcoded credentials (no real auth — just for UI testing)
const DEV_USERS: Record<string, { name: string; role: AuthUser['role'] }> = {
  'admin@dental.dev':  { name: 'Admin User',   role: 'admin' },
  'biller@dental.dev': { name: 'Billing Staff', role: 'biller' },
  'viewer@dental.dev': { name: 'View Only',     role: 'viewer' },
}
const DEV_PASSWORD = 'demo1234'

const SESSION_KEY = 'pms_auth_user'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null)
  const [isLoaded, setIsLoaded] = useState(false)

  useEffect(() => {
    const stored = sessionStorage.getItem(SESSION_KEY)
    if (stored) {
      try { setUser(JSON.parse(stored)) } catch { /* ignore */ }
    }
    setIsLoaded(true)
  }, [])

  const signIn = async (email: string, password: string) => {
    const lower = email.toLowerCase().trim()
    const match = DEV_USERS[lower]
    if (!match || password !== DEV_PASSWORD) {
      throw new Error('Invalid credentials')
    }
    const u: AuthUser = { name: match.name, email: lower, role: match.role }
    sessionStorage.setItem(SESSION_KEY, JSON.stringify(u))
    setUser(u)
  }

  const signOut = () => {
    sessionStorage.removeItem(SESSION_KEY)
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, isLoaded, signIn, signOut }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
