import { useQuery } from '@tanstack/react-query'
import {
  ArrowLeft,
  BicepsFlexed,
  Flame,
  Gauge,
  Pencil,
  RefreshCw,
  Scale,
  Target,
} from 'lucide-react'
import { Link } from 'react-router'

import { AdvisoryList } from '@/components/body/AdvisoryList'
import { BmiScale } from '@/components/body/BmiScale'
import { MacroSplit } from '@/components/body/MacroSplit'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { buttonVariants } from '@/components/ui/button-variants'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { PageHeader } from '@/components/ui/PageHeader'
import { Skeleton } from '@/components/ui/Skeleton'
import { StatCard } from '@/components/ui/StatCard'
import { useBodyAnalysis } from '@/hooks/useBodyAnalysis'
import {
  advisoriesBySeverity,
  BMI_ADVISORY_CODES,
  BMI_CATEGORY_LABELS,
  calorieTargetHint,
  goalOutlook,
} from '@/lib/body-analysis'
import { formatNumber } from '@/lib/format'
import { PROFILE_QUERY_KEY } from '@/lib/queryKeys'
import { getProfile } from '@/services/profile'
import type { BodyAnalysis, Profile } from '@/types/api'

function BmiCard({ analysis }: { analysis: BodyAnalysis }) {
  const { bmi } = analysis
  const notes = analysis.advisories.filter((advisory) => BMI_ADVISORY_CODES.has(advisory.code))
  return (
    <Card>
      <CardHeader
        title="Body Mass Index"
        description="A quick screening number, not an assessment of your health."
      />
      <CardContent className="space-y-5">
        <p className="text-3xl font-semibold tracking-tight tabular-nums">
          {bmi.value.toFixed(1)} <span className="text-sm font-medium text-muted">kg/m²</span>
        </p>
        <BmiScale bmi={bmi.value} />
        <dl className="grid gap-3 text-sm sm:grid-cols-3">
          <div>
            <dt className="text-muted">WHO range</dt>
            <dd className="font-medium">
              {bmi.who_category ? BMI_CATEGORY_LABELS[bmi.who_category] : 'Not used under 18'}
            </dd>
          </div>
          <div>
            <dt className="text-muted">Asian-Indian range</dt>
            <dd className="font-medium">
              {bmi.asian_indian_category
                ? BMI_CATEGORY_LABELS[bmi.asian_indian_category]
                : 'Not used under 18'}
            </dd>
          </div>
          <div>
            <dt className="text-muted">Healthy weight for your height</dt>
            <dd className="font-medium tabular-nums">
              {formatNumber(bmi.healthy_weight_min_kg)} to {formatNumber(bmi.healthy_weight_max_kg)}{' '}
              kg
            </dd>
          </div>
        </dl>
        <AdvisoryList advisories={notes} />
      </CardContent>
    </Card>
  )
}

function StepsCard({ analysis }: { analysis: BodyAnalysis }) {
  return (
    <Card>
      <CardHeader
        title="How each number is calculated"
        description="Your values put into the published equations, in order."
      />
      <CardContent>
        <ol className="divide-y divide-border">
          {analysis.steps.map((step, index) => (
            <li key={step.key} className="flex gap-4 py-4 first:pt-0 last:pb-0">
              <span className="grid size-7 shrink-0 place-items-center rounded-full bg-surface-muted text-xs font-semibold">
                {index + 1}
              </span>
              <div className="min-w-0 flex-1 space-y-1.5">
                <div className="flex flex-wrap items-baseline justify-between gap-x-4">
                  <h3 className="font-medium">{step.label}</h3>
                  <p className="font-semibold tabular-nums">
                    {formatNumber(step.value)}{' '}
                    <span className="text-sm text-muted">{step.unit}</span>
                  </p>
                </div>
                <code className="block overflow-x-auto rounded-md bg-surface-muted px-2.5 py-1.5 font-mono text-xs whitespace-nowrap sm:text-sm">
                  {step.formula}
                </code>
                <p className="text-sm text-muted">{step.explanation}</p>
              </div>
            </li>
          ))}
        </ol>
      </CardContent>
    </Card>
  )
}

function AnalysisContent({ analysis, profile }: { analysis: BodyAnalysis; profile?: Profile }) {
  const important = advisoriesBySeverity(analysis.advisories, 'important')
  const other = analysis.advisories.filter(
    (advisory) => advisory.severity !== 'important' && !BMI_ADVISORY_CODES.has(advisory.code),
  )
  const { macros } = analysis

  return (
    <div className="space-y-6">
      <AdvisoryList advisories={important} />

      <section aria-label="Summary" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Calorie target"
          value={formatNumber(analysis.calorie_target_kcal)}
          unit="kcal/day"
          icon={Flame}
          hint={calorieTargetHint(analysis, profile?.fitness_goal)}
        />
        <StatCard
          label="Maintenance (TDEE)"
          value={formatNumber(analysis.tdee_kcal)}
          unit="kcal/day"
          icon={Gauge}
          tone="neutral"
          hint={`BMR ${formatNumber(analysis.bmr_kcal)} kcal × ${analysis.activity_factor} for activity`}
        />
        <StatCard
          label="Protein"
          value={formatNumber(macros.protein_g)}
          unit="g/day"
          icon={BicepsFlexed}
          tone="protein"
          hint={`${macros.protein_g_per_kg} g per kg of ${formatNumber(macros.protein_reference_weight_kg)} kg`}
        />
        <StatCard
          label="BMI"
          value={analysis.bmi.value.toFixed(1)}
          icon={Scale}
          tone="neutral"
          hint={
            analysis.bmi.who_category
              ? `${BMI_CATEGORY_LABELS[analysis.bmi.who_category]} (WHO)`
              : 'Adult ranges do not apply under 18'
          }
        />
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader title="Daily macro targets" description="Share of your calorie target." />
          <CardContent>
            <MacroSplit macros={macros} detailed />
          </CardContent>
        </Card>
        <Card>
          <CardHeader title="Towards your target" />
          <CardContent className="space-y-4">
            <div className="flex gap-3">
              <Target
                className="mt-0.5 size-5 shrink-0 text-brand-700 dark:text-brand-400"
                aria-hidden
              />
              <p className="text-sm">{goalOutlook(analysis, profile?.target_weight_kg)}</p>
            </div>
            {analysis.bmr_katch_mcardle_kcal !== null && (
              <p className="text-sm text-muted">
                With your body-fat percentage, the Katch-McArdle equation gives a BMR of{' '}
                {formatNumber(analysis.bmr_katch_mcardle_kcal)} kcal, compared with{' '}
                {formatNumber(analysis.bmr_kcal)} kcal from Mifflin-St Jeor. Targets use Mifflin-St
                Jeor.
              </p>
            )}
            <p className="text-sm text-muted">
              Weigh yourself regularly. If your weight has not moved as expected after 2 to 3 weeks,
              adjust your calorie target by about 100 to 200 kcal.
            </p>
          </CardContent>
        </Card>
      </div>

      <BmiCard analysis={analysis} />
      <StepsCard analysis={analysis} />

      {other.length > 0 && (
        <Card>
          <CardHeader title="Things to know" />
          <CardContent>
            <AdvisoryList advisories={other} />
          </CardContent>
        </Card>
      )}

      <details className="group rounded-card border border-border bg-surface p-5 shadow-card sm:p-6">
        <summary className="cursor-pointer text-base font-semibold tracking-tight">Sources</summary>
        <ul className="mt-4 list-disc space-y-1.5 pl-5 text-sm text-muted">
          {analysis.references.map((reference) => (
            <li key={reference}>{reference}</li>
          ))}
        </ul>
      </details>
    </div>
  )
}

export default function BodyAnalysisPage() {
  const analysis = useBodyAnalysis()
  // For the goal wording and target weight; the analysis itself does not need it.
  const profile = useQuery({
    queryKey: PROFILE_QUERY_KEY,
    queryFn: ({ signal }) => getProfile(signal),
  })

  return (
    <>
      <Link
        to="/dashboard"
        className="mb-4 inline-flex items-center gap-1.5 text-sm font-medium text-muted hover:text-foreground"
      >
        <ArrowLeft className="size-4" aria-hidden />
        Dashboard
      </Link>
      <PageHeader
        title="Body analysis"
        description="Estimates from your profile, recalculated whenever you change it. They are a starting point, not medical advice."
        actions={
          <Link to="/profile" className={buttonVariants({ variant: 'outline' })}>
            <Pencil className="size-4" aria-hidden />
            Edit profile
          </Link>
        }
      />
      {analysis.isPending && (
        <div className="space-y-6" aria-busy="true">
          <span className="sr-only">Calculating your targets</span>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {[0, 1, 2, 3].map((index) => (
              <Skeleton key={index} className="h-32 rounded-card" />
            ))}
          </div>
          <Skeleton className="h-64 rounded-card" />
        </div>
      )}
      {analysis.isError && (
        <Alert tone="danger" title="Your body analysis could not be loaded">
          <p>{analysis.error.message}</p>
          <Button
            variant="outline"
            size="sm"
            icon={RefreshCw}
            className="mt-3"
            onClick={() => void analysis.refetch()}
          >
            Try again
          </Button>
        </Alert>
      )}
      {analysis.data && <AnalysisContent analysis={analysis.data} profile={profile.data} />}
    </>
  )
}
