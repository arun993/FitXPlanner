import { MonitorSmartphone } from 'lucide-react'
import { useState } from 'react'

import { ChangePasswordForm } from '@/components/auth/ChangePasswordForm'
import { SignOutButton } from '@/components/auth/SignOutButton'
import { UpgradeGuestForm } from '@/components/auth/UpgradeGuestForm'
import { ThemeSelector } from '@/components/theme/ThemeSelector'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { Modal } from '@/components/ui/Modal'
import { PageHeader } from '@/components/ui/PageHeader'
import { getSection } from '@/config/sections'
import { useAuth, useCurrentUser } from '@/hooks/useAuth'
import { useToast } from '@/hooks/useToast'
import { formatDate } from '@/lib/format'
import { ApiError } from '@/services/api'
import { signOutEverywhere } from '@/services/auth'

const SECTION = getSection('settings')

function SignOutEverywhereCard() {
  const { signOut } = useAuth()
  const toast = useToast()
  const [confirming, setConfirming] = useState(false)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const confirm = async () => {
    setPending(true)
    setError(null)
    try {
      await signOutEverywhere()
      signOut()
      toast.success('Signed out on every device')
    } catch (caught) {
      setError(
        caught instanceof ApiError ? caught.message : 'Something went wrong. Please try again.',
      )
      setPending(false)
    }
  }

  return (
    <Card>
      <CardHeader
        title="Sessions"
        description="Lost a phone or used a shared computer? End every session at once."
      />
      <CardContent className="flex flex-wrap gap-3">
        <SignOutButton variant="outline" />
        <Button variant="outline" icon={MonitorSmartphone} onClick={() => setConfirming(true)}>
          Sign out on every device
        </Button>
      </CardContent>
      <Modal
        open={confirming}
        onClose={() => setConfirming(false)}
        size="sm"
        title="Sign out on every device?"
        description="Every device, including this one, will need your password again."
        footer={
          <>
            <Button variant="outline" onClick={() => setConfirming(false)}>
              Cancel
            </Button>
            <Button variant="danger" loading={pending} onClick={confirm}>
              Sign out everywhere
            </Button>
          </>
        }
      >
        {error ? (
          <Alert tone="danger">{error}</Alert>
        ) : (
          <p className="text-sm text-muted">Your data is not affected.</p>
        )}
      </Modal>
    </Card>
  )
}

export default function SettingsPage() {
  const user = useCurrentUser()

  return (
    <>
      <PageHeader title={SECTION.label} description={SECTION.summary} />
      <div className="grid max-w-3xl gap-6">
        <Card>
          <CardHeader
            title="Appearance"
            description="Choose light, dark, or match your device. Saved on this device."
          />
          <CardContent>
            <ThemeSelector className="max-w-md" />
          </CardContent>
        </Card>

        {user.is_guest ? (
          <Card>
            <CardHeader
              title="Keep your data"
              description="Create an account to keep your profile and everything you add."
            />
            <CardContent className="space-y-5">
              {user.guest_expires_at && (
                <Alert tone="info">
                  This guest account and its data are deleted on {formatDate(user.guest_expires_at)}
                  .
                </Alert>
              )}
              <div className="max-w-md">
                <UpgradeGuestForm />
              </div>
              <div className="border-t border-border pt-5">
                <SignOutButton variant="outline" />
              </div>
            </CardContent>
          </Card>
        ) : (
          <>
            <Card>
              <CardHeader
                title="Password"
                description={`Signed in as ${user.email}. Changing the password signs out your other devices.`}
              />
              <CardContent>
                <ChangePasswordForm />
              </CardContent>
            </Card>
            <SignOutEverywhereCard />
          </>
        )}
      </div>
    </>
  )
}
