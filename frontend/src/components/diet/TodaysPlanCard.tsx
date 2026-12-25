import { useQuery } from '@tanstack/react-query'
import { ArrowRight, Salad } from 'lucide-react'
import { Link } from 'react-router'

import { buttonVariants } from '@/components/ui/button-variants'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { Skeleton } from '@/components/ui/Skeleton'
import { MEAL_LABELS } from '@/lib/diet'
import { formatNumber, formatRupees } from '@/lib/format'
import { FOLLOWED_PLAN_QUERY_KEY } from '@/lib/queryKeys'
import { ApiError } from '@/services/api'
import { getCurrentPlan } from '@/services/diet'

/** The dashboard's view of the plan being followed: each meal with its calories and cost. */
export function TodaysPlanCard() {
  const plan = useQuery({
    queryKey: FOLLOWED_PLAN_QUERY_KEY,
    queryFn: ({ signal }) => getCurrentPlan(signal, true),
  })
  const none = plan.error instanceof ApiError && plan.error.status === 404
  const data = plan.data

  return (
    <Card className="mt-6">
      <CardHeader
        title="Today’s meals"
        description={data ? data.name : 'The diet plan you follow.'}
        action={
          <Link to="/diet" className={buttonVariants({ variant: 'secondary', size: 'sm' })}>
            {none ? 'Make a plan' : 'Open the plan'}
            <ArrowRight className="size-4" aria-hidden />
          </Link>
        }
      />
      <CardContent>
        {plan.isPending && <Skeleton className="h-24 w-full" />}
        {none && (
          <p className="flex items-center gap-2 text-sm text-muted">
            <Salad className="size-4" aria-hidden />
            No saved diet plan yet. The Diet Planner makes one from your targets and budget.
          </p>
        )}
        {plan.isError && !none && <p className="text-sm text-muted">{plan.error.message}</p>}
        {data && (
          <>
            <ul className="divide-y divide-border text-sm" aria-label="Today’s meals">
              {data.meals.map((meal) => (
                <li key={meal.id} className="flex items-baseline justify-between gap-4 py-2">
                  <span className="min-w-0">
                    <span className="font-medium">{MEAL_LABELS[meal.meal_type]}</span>
                    <span className="text-muted"> · {meal.name}</span>
                  </span>
                  <span className="shrink-0 text-muted tabular-nums">
                    {formatNumber(meal.totals.kcal, 0)} kcal
                  </span>
                </li>
              ))}
            </ul>
            <p className="mt-3 text-sm tabular-nums">
              <span className="font-semibold">{formatNumber(data.totals.kcal, 0)} kcal</span>
              <span className="text-muted">
                {' '}
                · {formatNumber(data.totals.protein_g, 0)} g protein · estimated{' '}
                {formatRupees(data.cost.total_inr)} of your{' '}
                {formatRupees(data.cost.daily_budget_inr)} budget
              </span>
            </p>
          </>
        )}
      </CardContent>
    </Card>
  )
}
