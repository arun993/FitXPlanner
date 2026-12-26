import { UserRound } from 'lucide-react'
import { lazy, Suspense, useState } from 'react'

import { Button } from '@/components/ui/Button'
import { Modal } from '@/components/ui/Modal'
import { Spinner } from '@/components/ui/Spinner'
import { useCurrentUser } from '@/hooks/useAuth'
import { formatDate } from '@/lib/format'

// The banner is part of the app shell, so the form (and the form libraries it needs)
// downloads only when a guest opens the dialog, not with every page (ROADMAP D24).
const UpgradeGuestForm = lazy(async () => ({
  default: (await import('@/components/auth/UpgradeGuestForm')).UpgradeGuestForm,
}))

/** Reminds guests that their data is temporary and offers to keep it. */
export function GuestBanner() {
  const user = useCurrentUser()
  const [open, setOpen] = useState(false)
  if (!user.is_guest) return null

  return (
    <>
      <div className="mb-6 flex flex-col gap-3 rounded-xl border border-sky-200 bg-sky-50 p-4 text-sm text-sky-900 sm:flex-row sm:items-center sm:justify-between dark:border-sky-900 dark:bg-sky-950/60 dark:text-sky-100">
        <p className="flex gap-3">
          <UserRound className="mt-0.5 size-4 shrink-0" aria-hidden />
          <span>
            <strong className="font-semibold">You are using a guest account</strong> with a sample
            profile you can edit.
            {user.guest_expires_at && (
              <> It and its data are deleted on {formatDate(user.guest_expires_at)}.</>
            )}
          </span>
        </p>
        <Button
          size="sm"
          className="shrink-0 self-start sm:self-auto"
          onClick={() => setOpen(true)}
        >
          Create account
        </Button>
      </div>
      <Modal
        open={open}
        onClose={() => setOpen(false)}
        title="Create your account"
        description="Your profile and everything else you have added stay with the new account."
      >
        <Suspense
          fallback={
            <div className="grid place-items-center py-10">
              <Spinner label="Loading" />
            </div>
          }
        >
          <UpgradeGuestForm onDone={() => setOpen(false)} />
        </Suspense>
      </Modal>
    </>
  )
}
