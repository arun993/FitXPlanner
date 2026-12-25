import { ArrowRight, BicepsFlexed, Flame, Scale, Wallet } from 'lucide-react'
import { Link } from 'react-router'

import { Badge } from '@/components/ui/Badge'
import { PageHeader } from '@/components/ui/PageHeader'
import { StatCard } from '@/components/ui/StatCard'
import { SECTIONS } from '@/config/sections'
import { useCurrentUser } from '@/hooks/useAuth'
import { firstName, formatLongDate, greeting } from '@/lib/format'

const EXPLORE = SECTIONS.filter(
  (section) => section.id !== 'dashboard' && section.id !== 'settings',
)

export default function DashboardPage() {
  const user = useCurrentUser()
  const now = new Date()

  return (
    <>
      <PageHeader
        title={`${greeting(now)}, ${firstName(user.full_name)}`}
        documentTitle="Dashboard"
        description={formatLongDate(now)}
      />

      {/* The values arrive with body analysis (Phase 4) and progress tracking (Phase 8). */}
      <section aria-labelledby="targets-heading">
        <h2 id="targets-heading" className="sr-only">
          Daily targets
        </h2>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <StatCard
            label="Calorie target"
            value="—"
            unit="kcal"
            icon={Flame}
            hint="Calculated from your profile (Phase 4)"
          />
          <StatCard
            label="Protein target"
            value="—"
            unit="g"
            icon={BicepsFlexed}
            tone="protein"
            hint="Based on your goal and body weight (Phase 4)"
          />
          <StatCard
            label="Daily food budget"
            value="—"
            icon={Wallet}
            tone="carbs"
            hint="Set during onboarding (Phase 3)"
          />
          <StatCard
            label="Current weight"
            value="—"
            unit="kg"
            icon={Scale}
            tone="neutral"
            hint="Updated from your check-ins (Phase 8)"
          />
        </div>
      </section>

      <section aria-labelledby="explore-heading" className="mt-10">
        <h2 id="explore-heading" className="text-lg font-semibold tracking-tight">
          Explore FitPlanner
        </h2>
        <p className="mt-1 text-sm text-muted">Each section opens up as its phase is built.</p>
        <ul className="mt-4 grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {EXPLORE.map(({ id, path, label, summary, icon: Icon, phase }) => (
            <li key={id}>
              <Link
                to={path}
                className="group flex h-full items-start gap-4 rounded-card border border-border bg-surface p-5 shadow-card transition hover:border-brand-600/40 hover:shadow-elevated"
              >
                <span className="grid size-10 shrink-0 place-items-center rounded-xl bg-brand-50 text-brand-700 dark:bg-brand-950 dark:text-brand-300">
                  <Icon className="size-5" aria-hidden />
                </span>
                <span className="min-w-0 flex-1">
                  <span className="flex items-center justify-between gap-2">
                    <span className="font-semibold">{label}</span>
                    <ArrowRight
                      className="size-4 shrink-0 text-muted transition-transform group-hover:translate-x-0.5 group-hover:text-foreground"
                      aria-hidden
                    />
                  </span>
                  <span className="mt-1 block text-sm text-muted">{summary}</span>
                  <Badge className="mt-3">Phase {phase}</Badge>
                </span>
              </Link>
            </li>
          ))}
        </ul>
      </section>
    </>
  )
}
