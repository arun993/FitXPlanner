import { useContext } from 'react'

import { AuthContext, type AuthContextValue } from '@/context/auth-context'
import type { CurrentUser } from '@/types/api'

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used inside <AuthProvider>')
  return context
}

/** The signed-in user. Only use it below <RequireAuth>, where a user always exists. */
export function useCurrentUser(): CurrentUser {
  const { user } = useAuth()
  if (!user)
    throw new Error('useCurrentUser must be used inside a route protected by <RequireAuth>')
  return user
}
