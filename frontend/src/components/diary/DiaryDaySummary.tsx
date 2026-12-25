import { Link } from 'react-router'
import { Cell, Pie, PieChart } from 'recharts'

import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { ProgressBar, type ProgressTone } from '@/components/ui/ProgressBar'
import { cn } from '@/lib/cn'
import { remainingText } from '@/lib/diary'
import { energySplit } from '@/lib/foods'
import { formatNumber } from '@/lib/format'
import type { DiaryDay, PlanNutrients } from '@/types/api'

const ROWS: { key: keyof PlanNutrients; label: string; unit: string; tone: ProgressTone }[] = [
  { key: 'protein_g', label: 'Protein', unit: 'g', tone: 'protein' },
  { key: 'carbs_g', label: 'Carbohydrates', unit: 'g', tone: 'carbs' },
  { key: 'fat_g', label: 'Fat', unit: 'g', tone: 'fat' },
  { key: 'fibre_g', label: 'Fibre', unit: 'g', tone: 'fibre' },
]

const SLICES = [
  { key: 'protein', label: 'Protein', color: 'var(--color-protein)', swatch: 'bg-protein' },
  { key: 'carbs', label: 'Carbohydrates', color: 'var(--color-carbs)', swatch: 'bg-carbs' },
  { key: 'fat', label: 'Fat', color: 'var(--color-fat)', swatch: 'bg-fat' },
] as const

/** Where the day's calories came from: a ring chart with the same numbers as text. */
function EnergySplit({ totals }: { totals: PlanNutrients }) {
  const split = energySplit(totals)
  if (!split) return null
  const data = SLICES.map((slice) => ({ ...slice, value: split[slice.key] }))
  return (
    <div className="flex items-center gap-5 border-t border-border pt-4">
      <div aria-hidden className="shrink-0">
        <PieChart width={112} height={112} accessibilityLayer={false}>
          <Pie
            data={data}
            dataKey="value"
            innerRadius={34}
            outerRadius={52}
            paddingAngle={2}
            stroke="none"
            isAnimationActive={false}
          >
            {data.map((slice) => (
              <Cell key={slice.key} fill={slice.color} />
            ))}
          </Pie>
        </PieChart>
      </div>
      <div className="min-w-0">
        <p className="text-sm font-medium">Where the calories came from</p>
        <ul className="mt-2 space-y-1 text-sm" aria-label="Share of calories">
          {data.map((slice) => (
            <li key={slice.key} className="flex items-center gap-2">
              <span aria-hidden className={cn('size-2.5 rounded-full', slice.swatch)} />
              <span className="text-muted">{slice.label}</span>
              <span className="font-medium tabular-nums">{slice.value}%</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}

/** The day's intake against the targets: calories eaten and left, the macros and fibre. */
export function DiaryDaySummary({ day }: { day: DiaryDay }) {
  const { targets, totals } = day
  const over = day.remaining_kcal !== null && day.remaining_kcal < 0

  return (
    <Card>
      <CardHeader
        title="Day total"
        description={targets ? 'Against your current targets.' : 'Set up your profile for targets.'}
      />
      <CardContent className="space-y-4">
        <dl className="grid grid-cols-3 gap-3 text-center">
          <div className="rounded-xl bg-surface-muted px-2 py-3">
            <dt className="text-xs text-muted">Eaten</dt>
            <dd className="text-lg font-semibold tabular-nums">{formatNumber(totals.kcal, 0)}</dd>
          </div>
          <div className="rounded-xl bg-surface-muted px-2 py-3">
            <dt className="text-xs text-muted">Target</dt>
            <dd className="text-lg font-semibold tabular-nums">
              {targets ? formatNumber(targets.kcal, 0) : '—'}
            </dd>
          </div>
          <div
            className={cn(
              'rounded-xl px-2 py-3',
              over ? 'bg-amber-50 dark:bg-amber-950' : 'bg-brand-50 dark:bg-brand-950',
            )}
          >
            <dt className="text-xs text-muted">{over ? 'Over' : 'Left'}</dt>
            <dd className="text-lg font-semibold tabular-nums">
              {day.remaining_kcal === null
                ? '—'
                : formatNumber(Math.abs(Math.round(day.remaining_kcal)), 0)}
            </dd>
          </div>
        </dl>
        {targets && (
          <>
            <ProgressBar
              label="Calories"
              value={totals.kcal}
              max={targets.kcal}
              tone={over ? 'warning' : 'brand'}
              valueLabel={`${formatNumber(totals.kcal, 0)} of ${formatNumber(targets.kcal, 0)} kcal · ${remainingText(day.remaining_kcal ?? 0)}`}
            />
            {ROWS.map((row) => (
              <ProgressBar
                key={row.key}
                label={row.label}
                value={totals[row.key]}
                max={targets[row.key]}
                tone={row.tone}
                valueLabel={`${formatNumber(totals[row.key], 0)} of ${formatNumber(targets[row.key], 0)} ${row.unit}`}
              />
            ))}
            <p className="text-xs text-muted">
              Targets come from your{' '}
              <Link
                to="/dashboard/body-analysis"
                className="font-medium text-brand-700 hover:underline dark:text-brand-300"
              >
                body analysis
              </Link>
              . Nutrients are the foods’ published values per 100 g times the grams.
            </p>
          </>
        )}
        <EnergySplit totals={totals} />
      </CardContent>
    </Card>
  )
}
