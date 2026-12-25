import { LogOut } from 'lucide-react'

import { ThemeSelector } from '@/components/theme/ThemeSelector'
import { Button } from '@/components/ui/Button'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { PageHeader } from '@/components/ui/PageHeader'
import { getSection } from '@/config/sections'
import { useAuth, useCurrentUser } from '@/hooks/useAuth'

const SECTION = getSection('settings')

export default function SettingsPage() {
  const user = useCurrentUser()
  const { signOut } = useAuth()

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

        <Card>
          <CardHeader title="Account" description={`Signed in as ${user.email}.`} />
          <CardContent className="space-y-4">
            <Button variant="outline" icon={LogOut} onClick={signOut}>
              Sign out
            </Button>
            <p className="text-sm text-muted">
              Changing your password and signing out on every device are built in Phase 3.
            </p>
          </CardContent>
        </Card>
      </div>
    </>
  )
}
