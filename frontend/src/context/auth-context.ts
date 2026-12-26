import { createContext } from 'react'

import type { CurrentUser } from '@/types/api'

/**
 * loading:       a stored token is being checked with GET /auth/me
 * anonymous:     nobody is signed in
 * authenticated: `user` is set
 * error:         the account could not be loaded (server unreachable); `retry` tries again
 */
export type AuthStatus = 'loading' | 'anonymous' | 'authenticated' | 'error'

export interface AuthContextValue {
  status: AuthStatus
  /** Set only while status is 'authenticated'. */
  user: CurrentUser | null
  error: Error | null
  /** Adopt a new access token: checks it with GET /auth/me, then starts the session. */
  signIn: (accessToken: string) => Promise<CurrentUser>
  signOut: () => void
  retry: () => void
}

export const AuthContext = createContext<AuthContextValue | null>(null)
