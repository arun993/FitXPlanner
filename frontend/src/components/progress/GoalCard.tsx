import { Target } from 'lucide-react'

import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { EmptyState } from '@/components/ui/EmptyState'
import { ProgressBar } from '@/components/ui/ProgressBar'
import { mediumDate } from '@/lib/dates'
import { formatNumber } from '@/lib/format'
import { formatDelta, goalSentence } from '@/lib/progress'
import type { GoalProgress } from '@/types/api'

/** Goal completion: from the first check-in to the profile's target weight. */
export function GoalCard({ goal }: { goal: GoalProgress | null }) {
  if (!goal) {
    return (
      <Card>
        <EmptyState
          icon={Target}
          title="No check-ins yet"
          description="Record your weight to start. Your first check-in is the starting point for your goal."
        />
      </Card>
    )
  }
  const percent = goal.completion_pct
  const stats = [
    { label: 'Start', value: goal.start_weight_kg, date: goal.start_date },
    { label: 'Now', value: goal.current_weight_kg, date: goal.current_date },
    { label: 'Target', value: goal.target_weight_kg, date: null },
  ]

  return (
    <Card>
      <CardHeader
        title="Goal"
        description={
          goal.direction === 'maintain' ? 'Keeping your weight' : `Weight ${goal.direction}`
        }
        action={
          <p className="text-right">
            <span className="text-2xl font-semibold tabular-nums">
              {percent === null ? (goal.reached ? 'On target' : 'Off target') : `${percent}%`}
            </span>
            {percent !== null && <span className="block text-xs text-muted">complete</span>}
          </p>
        }
      />
      <CardContent className="space-y-4">
        {percent !== null && (
          <ProgressBar
            label="Goal completion"
            hideLabel
            value={percent}
            max={100}
            valueLabel={`${percent}% of the way from ${formatNumber(goal.start_weight_kg)} kg to ${formatNumber(goal.target_weight_kg)} kg`}
          />
        )}
        <dl className="grid grid-cols-3 gap-3">
          {stats.map((stat) => (
            <div key={stat.label} className="rounded-xl bg-surface-muted px-3 py-2.5">
              <dt className="text-xs text-muted">{stat.label}</dt>
              <dd className="font-semibold tabular-nums">{formatNumber(stat.value)} kg</dd>
              {stat.date && <dd className="text-xs text-muted">{mediumDate(stat.date)}</dd>}
            </div>
          ))}
        </dl>
        <p className="text-sm">
          <span className="font-medium tabular-nums">
            {Math.abs(goal.change_kg) < 0.05
              ? 'No change since your first check-in.'
              : `${formatDelta(goal.change_kg, 'kg')} since your first check-in.`}
          </span>{' '}
          <span className="text-muted">{goalSentence(goal)}</span>
        </p>
      </CardContent>
    </Card>
  )
}
