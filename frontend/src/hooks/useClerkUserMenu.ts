/**
 * Safe wrapper around Clerk user/session hooks.
 * Returns empty state when ClerkProvider is not mounted (dev mode without Clerk key).
 */
import { useState, useEffect } from 'react'

interface ClerkUserMenuState {
  name: string | null
  email: string | null
  onSignOut: (() => void) | null
  isReady: boolean
}

export function useClerkUserMenu(): ClerkUserMenuState {
  const [state, setState] = useState<ClerkUserMenuState>({
    name: null,
    email: null,
    onSignOut: null,
    isReady: false,
  })

  useEffect(() => {
    // Clerk attaches itself to window.Clerk after ClerkProvider mounts
    const clerk = (window as Window & { Clerk?: { user?: { firstName?: string; primaryEmailAddress?: { emailAddress: string } }; session?: unknown; signOut: () => void } }).Clerk
    if (!clerk) {
      setState({ name: null, email: null, onSignOut: null, isReady: true })
      return
    }
    const user = clerk.user
    if (!user) {
      setState({ name: null, email: null, onSignOut: null, isReady: true })
      return
    }
    setState({
      name: user.firstName ?? null,
      email: user.primaryEmailAddress?.emailAddress ?? null,
      onSignOut: () => clerk.signOut(),
      isReady: true,
    })
  }, [])

  return state
}
