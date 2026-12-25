import { Check } from 'lucide-react'

import { Badge } from '@/components/ui/Badge'
import { Card } from '@/components/ui/Card'
import { EmptyState } from '@/components/ui/EmptyState'
import { PageHeader } from '@/components/ui/PageHeader'
import type { Section } from '@/config/sections'

export function PlannedFeatureList({ features }: { features: string[] }) {
  return (
    <ul className="space-y-2.5 text-left">
      {features.map((feature) => (
        <li key={feature} className="flex gap-2.5 text-sm">
          <Check
            className="mt-0.5 size-4 shrink-0 text-brand-600 dark:text-brand-400"
            aria-hidden
          />
          <span>{feature}</span>
        </li>
      ))}
    </ul>
  )
}

/** Stand-in for a section whose feature is built in a later phase (see docs/ROADMAP.md). */
export default function PlannedSectionPage({ section }: { section: Section }) {
  return (
    <>
      <PageHeader title={section.label} description={section.summary} />
      <Card>
        <EmptyState
          icon={section.icon}
          title={`${section.label} is on the way`}
          description="This section is part of the development roadmap. When it is built, it will offer:"
          action={<Badge tone="info">Arrives in Phase {section.phase}</Badge>}
        >
          <PlannedFeatureList features={section.plannedFeatures} />
        </EmptyState>
      </Card>
    </>
  )
}
