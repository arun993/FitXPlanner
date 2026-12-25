import { useQuery } from '@tanstack/react-query'
import { ArrowRight } from 'lucide-react'
import { Link } from 'react-router'

import { buttonVariants } from '@/components/ui/button-variants'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { ProgressBar } from '@/components/ui/ProgressBar'
import { Skeleton } from '@/components/ui/Skeleton'
import { mediumDate, todayLocal } from '@/lib/dates'
import { formatNumber } from '@/lib/format'
import { goalSentence } from '@/lib/progress'
import { PROGRESS_QUERY_KEY } from '@/lib/queryKeys'
import { getProgressSummary } from '@/services/progress'

/** The dashboard's view of the weight goal: completion and the latest check-in. */
export function GoalSnapshotCard() {
  const today = todayLocal()
  const summary = useQuery({
    queryKey: [...PROGRESS_QUERY_KEY, 'summary', today],
    queryFn: ({ signal }) => getProgressSummary(today, signal),
  })
  const goal = summary.data?.goal

  return (
    <Card>
      <CardHeader
        title="Weight goal"
        description={
          goal
            ? `Latest check-in: ${formatNumber(goal.current_weight_kg)} kg on ${mediumDate(goal.current_date)}.`
            : 'From your progress check-ins.'
        }
        action={
          <Link to="/progress" className={buttonVariants({ variant: 'secondary', size: 'sm' })}>
            {goal ? 'Open progress' : 'Record weight'}
            <ArrowRight className="size-4" aria-hidden />
          </Link>
        }
      />
      <CardContent className="space-y-3">
        {summary.isPending && <Skeleton className="h-16 w-full" />}
        {summary.isError && <p className="text-sm text-muted">{summary.error.message}</p>}
        {summary.data && !goal && (
          <p className="text-sm text-muted">
            No check-ins yet. Your first one is the starting point for your goal.
          </p>
        )}
        {goal && (
          <>
            {goal.completion_pct !== null && (
              <ProgressBar
                label="Goal completion"
                value={goal.completion_pct}
                max={100}
                valueLabel={`${goal.completion_pct}%`}
              />
            )}
            <p className="text-sm text-muted">{goalSentence(goal)}</p>
          </>
        )}
      </CardContent>
    </Card>
  )
}
