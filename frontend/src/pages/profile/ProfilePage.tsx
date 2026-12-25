import { Mail, UserRound } from 'lucide-react'

import { Badge } from '@/components/ui/Badge'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { EmptyState } from '@/components/ui/EmptyState'
import { PageHeader } from '@/components/ui/PageHeader'
import { getSection } from '@/config/sections'
import { useCurrentUser } from '@/hooks/useAuth'
import { PlannedFeatureList } from '@/pages/PlannedSectionPage'

const SECTION = getSection('profile')

export default function ProfilePage() {
  const user = useCurrentUser()

  return (
    <>
      <PageHeader title={SECTION.label} description={SECTION.summary} />
      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-1">
          <CardHeader title="Account" description="The details you signed up with." />
          <CardContent>
            <dl className="space-y-4 text-sm">
              <div className="flex gap-3">
                <UserRound className="mt-0.5 size-4 shrink-0 text-muted" aria-hidden />
                <div className="min-w-0">
                  <dt className="text-muted">Name</dt>
                  <dd className="truncate font-medium">{user.full_name}</dd>
                </div>
              </div>
              <div className="flex gap-3">
                <Mail className="mt-0.5 size-4 shrink-0 text-muted" aria-hidden />
                <div className="min-w-0">
                  <dt className="text-muted">Email</dt>
                  <dd className="truncate font-medium">{user.email}</dd>
                </div>
              </div>
            </dl>
          </CardContent>
        </Card>

        <Card className="lg:col-span-2">
          <EmptyState
            icon={SECTION.icon}
            title="Body and diet profile"
            description="Viewing and editing these details is built in Phase 3:"
            action={<Badge tone="info">Arrives in Phase {SECTION.phase}</Badge>}
          >
            <PlannedFeatureList features={SECTION.plannedFeatures} />
          </EmptyState>
        </Card>
      </div>
    </>
  )
}
