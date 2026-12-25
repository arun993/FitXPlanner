import { Navigate, Outlet, useLocation, useSearchParams } from 'react-router'

import { FullPageError, FullPageLoader } from '@/components/routing/FullPageStatus'
import { useAuth } from '@/hooks/useAuth'
import { loginPathFor, safeRedirectPath } from '@/lib/redirect'

/** Children render only for signed-in users; others go to /login and come back afterwards. */
export function RequireAuth() {
  const { status, error, retry } = useAuth()
  const location = useLocation()

  if (status === 'loading') return <FullPageLoader label="Loading your account" />
  if (status === 'error') {
    return (
      <FullPageError
        title="We couldn't load your account"
        message={error?.message ?? 'Please check your connection and try again.'}
        onRetry={retry}
      />
    )
  }
  if (status === 'anonymous') return <Navigate to={loginPathFor(location)} replace />
  return <Outlet />
}

/** The onboarding gate: the app is available once the user has a profile. */
export function RequireProfile() {
  const { user } = useAuth()
  if (!user?.has_profile) return <Navigate to="/onboarding" replace />
  return <Outlet />
}

/** Sign-in and registration pages; signed-in users continue to `?next=` or the dashboard. */
export function GuestOnly() {
  const { status } = useAuth()
  const [searchParams] = useSearchParams()

  if (status === 'loading') return <FullPageLoader />
  if (status === 'authenticated') {
    return <Navigate to={safeRedirectPath(searchParams.get('next'))} replace />
  }
  return <Outlet />
}
