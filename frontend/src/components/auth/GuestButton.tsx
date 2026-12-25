import { UserRound } from 'lucide-react'
import { useState } from 'react'

import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { useAuth } from '@/hooks/useAuth'
import { ApiError } from '@/services/api'
import { startGuestSession } from '@/services/auth'

/** "Continue as guest": a private account with a sample profile, no email needed. */
export function GuestButton() {
  const { signIn } = useAuth()
  const [pending, setPending] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const start = async () => {
    setPending(true)
    setError(null)
    try {
      const { access_token } = await startGuestSession()
      await signIn(access_token) // GuestOnly then continues to ?next= or the dashboard
    } catch (caught) {
      setError(
        caught instanceof ApiError ? caught.message : 'Something went wrong. Please try again.',
      )
      setPending(false)
    }
  }

  return (
    <div>
      <div className="my-6 flex items-center gap-3 text-xs font-medium tracking-wide text-muted uppercase">
        <span className="h-px flex-1 bg-border" />
        or
        <span className="h-px flex-1 bg-border" />
      </div>
      <Button
        variant="outline"
        size="lg"
        fullWidth
        icon={UserRound}
        loading={pending}
        onClick={start}
      >
        Continue as guest
      </Button>
      <p className="mt-2 text-center text-xs text-muted">
        No email needed. You start with a sample profile and can save your data by creating an
        account later.
      </p>
      {error && (
        <Alert tone="danger" className="mt-4">
          {error}
        </Alert>
      )}
    </div>
  )
}
