import { LogOut } from 'lucide-react'
import { useState } from 'react'

import { Alert } from '@/components/ui/Alert'
import { Button, type ButtonProps } from '@/components/ui/Button'
import { Modal } from '@/components/ui/Modal'
import { useAuth } from '@/hooks/useAuth'
import { useToast } from '@/hooks/useToast'
import { ApiError } from '@/services/api'
import { deleteGuestAccount } from '@/services/auth'

type SignOutButtonProps = Omit<ButtonProps, 'onClick' | 'icon'> & { iconOnly?: boolean }

/**
 * Signs out. A guest has no password to come back with, so for guests it first asks, then
 * deletes the guest account and its data.
 */
export function SignOutButton({ iconOnly = false, children, ...buttonProps }: SignOutButtonProps) {
  const { user, signOut } = useAuth()
  const toast = useToast()
  const [confirming, setConfirming] = useState(false)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const close = () => {
    setConfirming(false)
    setError(null)
  }

  const leaveGuestAccount = async () => {
    setPending(true)
    setError(null)
    try {
      await deleteGuestAccount()
      signOut()
      toast.info('Guest account deleted')
    } catch (caught) {
      setError(
        caught instanceof ApiError ? caught.message : 'Something went wrong. Please try again.',
      )
      setPending(false)
    }
  }

  const label = user?.is_guest ? 'Leave guest account' : 'Sign out'

  return (
    <>
      <Button
        {...buttonProps}
        icon={LogOut}
        aria-label={iconOnly ? label : undefined}
        title={iconOnly ? label : undefined}
        onClick={() => (user?.is_guest ? setConfirming(true) : signOut())}
      >
        {iconOnly ? null : (children ?? label)}
      </Button>
      <Modal
        open={confirming}
        onClose={close}
        size="sm"
        title="Leave the guest account?"
        description="A guest account has no password, so you cannot come back to it."
        footer={
          <>
            <Button variant="outline" onClick={close}>
              Stay
            </Button>
            <Button variant="danger" loading={pending} onClick={leaveGuestAccount}>
              Leave and delete data
            </Button>
          </>
        }
      >
        <div className="space-y-3 text-sm">
          {error && <Alert tone="danger">{error}</Alert>}
          <p>Leaving deletes this account and everything in it.</p>
          <p className="text-muted">
            To keep your data, choose Stay and use Create account at the top of the page.
          </p>
        </div>
      </Modal>
    </>
  )
}
