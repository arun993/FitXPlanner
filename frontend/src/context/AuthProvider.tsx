import { useQuery, useQueryClient } from '@tanstack/react-query'
import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useSyncExternalStore,
  type ReactNode,
} from 'react'

import { AuthContext, type AuthContextValue, type AuthStatus } from '@/context/auth-context'
import { useToast } from '@/hooks/useToast'
import { CURRENT_USER_QUERY_KEY } from '@/lib/queryKeys'
import { session } from '@/lib/session'
import { configureApiClient } from '@/services/api'
import { getCurrentUser } from '@/services/auth'

// Every API request carries the session token, and a 401 on such a request ends the session.
configureApiClient({
  getToken: session.getToken,
  onUnauthorized: () => session.end('expired'),
})

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const toast = useToast()
  const token = useSyncExternalStore(session.subscribe, session.getToken, session.getToken)

  const currentUser = useQuery({
    queryKey: CURRENT_USER_QUERY_KEY,
    queryFn: ({ signal }) => getCurrentUser({ signal }),
    enabled: token !== null,
    staleTime: 5 * 60_000,
  })

  // When a session ends (not on a first visit), forget every response cached for it.
  // Queries still on screen, such as the public status page, are reset rather than removed
  // so they stay attached to their components and reload without the old token.
  const previousToken = useRef(token)
  useEffect(() => {
    const sessionEnded = previousToken.current !== null && token === null
    previousToken.current = token
    if (!sessionEnded) return
    queryClient.removeQueries({ type: 'inactive' })
    void queryClient.resetQueries({ type: 'active' })
    if (session.takeEndReason() === 'expired') {
      toast.info('Your session has ended', { description: 'Please sign in again.' })
    }
  }, [token, queryClient, toast])

  const signIn = useCallback(
    async (accessToken: string) => {
      // Check the token first, so a failure leaves the user signed out and the form intact.
      const user = await getCurrentUser({ accessToken })
      queryClient.setQueryData(CURRENT_USER_QUERY_KEY, user)
      session.start(accessToken)
      return user
    },
    [queryClient],
  )

  const signOut = useCallback(() => session.end('signed_out'), [])

  let status: AuthStatus = 'loading'
  if (token === null) status = 'anonymous'
  else if (currentUser.data) status = 'authenticated'
  else if (currentUser.isError) status = 'error'

  const { data, error, refetch } = currentUser
  const value = useMemo<AuthContextValue>(
    () => ({
      status,
      user: status === 'authenticated' ? (data ?? null) : null,
      error: status === 'error' ? error : null,
      signIn,
      signOut,
      retry: () => void refetch(),
    }),
    [status, data, error, refetch, signIn, signOut],
  )

  return <AuthContext value={value}>{children}</AuthContext>
}
