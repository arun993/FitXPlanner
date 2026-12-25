import { Link } from 'react-router'

import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { ProgressBar, type ProgressTone } from '@/components/ui/ProgressBar'
import { formatNumber, formatRupees } from '@/lib/format'
import type { PlanNutrients, PlanTargets } from '@/types/api'

interface PlanSummaryProps {
  totals: PlanNutrients
  cost: number
  targets: PlanTargets
  /** Shown while the totals include unsaved edits. */
  editing: boolean
}

const ROWS: { key: keyof PlanNutrients; label: string; unit: string; tone: ProgressTone }[] = [
  { key: 'kcal', label: 'Calories', unit: 'kcal', tone: 'brand' },
  { key: 'protein_g', label: 'Protein', unit: 'g', tone: 'protein' },
  { key: 'carbs_g', label: 'Carbohydrates', unit: 'g', tone: 'carbs' },
  { key: 'fat_g', label: 'Fat', unit: 'g', tone: 'fat' },
  { key: 'fibre_g', label: 'Fibre', unit: 'g', tone: 'fibre' },
]

/** The day's totals against the targets the plan was made for, and the estimated cost. */
export function PlanSummary({ totals, cost, targets, editing }: PlanSummaryProps) {
  const overBudget = cost > targets.daily_budget_inr
  return (
    <Card>
      <CardHeader
        title="Day total"
        description={editing ? 'Including your unsaved changes.' : 'Against the plan’s targets.'}
      />
      <CardContent className="space-y-4">
        {ROWS.filter((row) => row.key !== 'fibre_g' || targets.fibre_g > 0).map((row) => (
          <ProgressBar
            key={row.key}
            label={row.label}
            value={totals[row.key]}
            max={targets[row.key]}
            tone={row.tone}
            valueLabel={`${formatNumber(totals[row.key], 0)} of ${formatNumber(targets[row.key], 0)} ${row.unit}`}
          />
        ))}
        <div className="border-t border-border pt-4">
          <ProgressBar
            label="Estimated cost"
            value={cost}
            max={targets.daily_budget_inr}
            tone={overBudget ? 'danger' : 'brand'}
            valueLabel={`${formatRupees(cost)} of ${formatRupees(targets.daily_budget_inr)} a day`}
          />
          <p className="mt-2 text-xs text-muted">
            From editable typical prices, not market prices. Prices vary by city and season;{' '}
            <Link
              to="/calculator/prices"
              className="font-medium text-brand-700 hover:underline dark:text-brand-300"
            >
              set the prices you pay
            </Link>
            .
          </p>
        </div>
      </CardContent>
    </Card>
  )
}
