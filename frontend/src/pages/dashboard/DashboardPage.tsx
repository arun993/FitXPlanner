import { useQuery } from '@tanstack/react-query'
import { ArrowRight, BicepsFlexed, Flame, Scale, Wallet } from 'lucide-react'
import { Link } from 'react-router'

import { AdvisoryList } from '@/components/body/AdvisoryList'
import { TodayIntakeCard } from '@/components/diary/TodayIntakeCard'
import { TodaysPlanCard } from '@/components/diet/TodaysPlanCard'
import { MacroSplit } from '@/components/body/MacroSplit'
import { GoalSnapshotCard } from '@/components/progress/GoalSnapshotCard'
import { Badge } from '@/components/ui/Badge'
import { buttonVariants } from '@/components/ui/button-variants'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { PageHeader } from '@/components/ui/PageHeader'
import { Skeleton } from '@/components/ui/Skeleton'
import { StatCard } from '@/components/ui/StatCard'
import { DIET_OPTIONS, GOAL_OPTIONS, optionLabel } from '@/config/profile-options'
import { SECTIONS } from '@/config/sections'
import { useCurrentUser } from '@/hooks/useAuth'
import { useBodyAnalysis } from '@/hooks/useBodyAnalysis'
import { advisoriesBySeverity, calorieTargetHint, goalOutlook } from '@/lib/body-analysis'
import { firstName, formatLongDate, formatNumber, formatRupees, greeting } from '@/lib/format'
import { PROFILE_QUERY_KEY } from '@/lib/queryKeys'
import { getProfile } from '@/services/profile'

const EXPLORE = SECTIONS.filter(
  (section) => section.id !== 'dashboard' && section.id !== 'settings',
)
const ANALYSIS_PATH = '/dashboard/body-analysis'

export default function DashboardPage() {
  const user = useCurrentUser()
  const now = new Date()
  const profile = useQuery({
    queryKey: PROFILE_QUERY_KEY,
    queryFn: ({ signal }) => getProfile(signal),
  })
  const analysis = useBodyAnalysis()
  const data = profile.data
  const targets = analysis.data
  const profileHint = profile.isError ? 'Could not load your profile' : undefined
  const targetHint = analysis.isError ? 'Could not calculate your targets' : undefined

  return (
    <>
      <PageHeader
        title={`${greeting(now)}, ${firstName(user.full_name)}`}
        documentTitle="Dashboard"
        description={
          data
            ? `${formatLongDate(now)} · ${optionLabel(GOAL_OPTIONS, data.fitness_goal)}, ${optionLabel(DIET_OPTIONS, data.diet_preference).toLowerCase()}`
            : formatLongDate(now)
        }
      />

      {targets && (
        <AdvisoryList
          advisories={advisoriesBySeverity(targets.advisories, 'important')}
          className="mb-6"
        />
      )}

      <section aria-labelledby="targets-heading">
        <h2 id="targets-heading" className="sr-only">
          Daily targets
        </h2>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <StatCard
            label="Calorie target"
            value={targets ? formatNumber(targets.calorie_target_kcal) : '—'}
            unit="kcal"
            icon={Flame}
            loading={analysis.isPending}
            hint={targetHint ?? (targets && calorieTargetHint(targets, data?.fitness_goal))}
          />
          <StatCard
            label="Protein target"
            value={targets ? formatNumber(targets.macros.protein_g) : '—'}
            unit="g"
            icon={BicepsFlexed}
            tone="protein"
            loading={analysis.isPending}
            hint={
              targetHint ??
              (targets && `${targets.macros.protein_g_per_kg} g per kg of body weight`)
            }
          />
          <StatCard
            label="Daily food budget"
            value={data ? formatRupees(data.daily_budget_inr) : '—'}
            icon={Wallet}
            tone="carbs"
            loading={profile.isPending}
            hint={profileHint ?? `${data?.meals_per_day ?? '—'} meals a day, prices estimated`}
          />
          <StatCard
            label="Current weight"
            value={data ? formatNumber(data.current_weight_kg) : '—'}
            unit="kg"
            icon={Scale}
            tone="neutral"
            loading={profile.isPending}
            hint={profileHint ?? (data && `Target ${formatNumber(data.target_weight_kg)} kg`)}
          />
        </div>
      </section>

      <Card className="mt-6">
        <CardHeader
          title="Your daily targets"
          description="Estimates from your profile, using established equations."
          action={
            <Link
              to={ANALYSIS_PATH}
              className={buttonVariants({ variant: 'secondary', size: 'sm' })}
            >
              How they are calculated
              <ArrowRight className="size-4" aria-hidden />
            </Link>
          }
        />
        <CardContent>
          {analysis.isPending && <Skeleton className="h-20 w-full" />}
          {targets && (
            <div className="grid gap-6 lg:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)] lg:items-center">
              <MacroSplit macros={targets.macros} />
              <p className="text-sm text-muted">{goalOutlook(targets, data?.target_weight_kg)}</p>
            </div>
          )}
          {analysis.isError && <p className="text-sm text-muted">{analysis.error.message}</p>}
        </CardContent>
      </Card>

      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <TodayIntakeCard />
        <GoalSnapshotCard />
      </div>

      <TodaysPlanCard />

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
                  {phase > 8 && <Badge className="mt-3">Phase {phase}</Badge>}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      </section>
    </>
  )
}
