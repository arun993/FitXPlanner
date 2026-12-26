import { useInfiniteQuery } from '@tanstack/react-query'
import { ArrowLeft, History } from 'lucide-react'
import { Link } from 'react-router'

import { Alert } from '@/components/ui/Alert'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Card, CardContent } from '@/components/ui/Card'
import { EmptyState } from '@/components/ui/EmptyState'
import { PageHeader } from '@/components/ui/PageHeader'
import { Skeleton } from '@/components/ui/Skeleton'
import { formatDate, formatNumber, formatRupees } from '@/lib/format'
import { PLAN_HISTORY_QUERY_KEY } from '@/lib/queryKeys'
import { getPlanHistory } from '@/services/diet'
import type { DietPlanSummary } from '@/types/api'

const PAGE_SIZE = 20

function PlanRow({ plan }: { plan: DietPlanSummary }) {
  // The unsaved plan lives on the Diet Planner page.
  const to = plan.status === 'draft' ? '/diet' : `/diet/plans/${plan.id}`
  return (
    <li>
      <Link
        to={to}
        className="flex flex-col gap-1 rounded-lg px-3 py-3 transition-colors hover:bg-surface-muted sm:flex-row sm:items-center sm:justify-between"
      >
        <span className="min-w-0">
          <span className="flex flex-wrap items-center gap-2 font-medium">
            {plan.name}
            {plan.status === 'draft' && <Badge tone="warning">Not saved yet</Badge>}
            {plan.is_active && <Badge tone="brand">Current plan</Badge>}
          </span>
          <span className="block text-xs text-muted">
            {formatDate(plan.created_at)} · {plan.meal_count} meals
          </span>
        </span>
        <span className="text-sm text-muted tabular-nums">
          {formatNumber(plan.totals.kcal, 0)} kcal · {formatNumber(plan.totals.protein_g, 0)} g
          protein · estimated {formatRupees(plan.cost_inr)}
        </span>
      </Link>
    </li>
  )
}

export default function DietHistoryPage() {
  const history = useInfiniteQuery({
    queryKey: PLAN_HISTORY_QUERY_KEY,
    queryFn: ({ pageParam, signal }) =>
      getPlanHistory({ limit: PAGE_SIZE, offset: pageParam }, signal),
    initialPageParam: 0,
    getNextPageParam: (last) =>
      last.offset + last.limit < last.total ? last.offset + last.limit : undefined,
  })
  const plans = history.data?.pages.flatMap((page) => page.items) ?? []

  return (
    <>
      <Link
        to="/diet"
        className="mb-4 inline-flex items-center gap-1.5 text-sm font-medium text-muted hover:text-foreground"
      >
        <ArrowLeft className="size-4" aria-hidden />
        Diet Planner
      </Link>
      <PageHeader
        title="Previous plans"
        description="Your saved plans and the one you are working on, newest first."
      />
      <Card>
        <CardContent>
          {history.isPending && <Skeleton className="h-40 w-full" />}
          {history.isError && <Alert tone="danger">{history.error.message}</Alert>}
          {history.data && plans.length === 0 && (
            <EmptyState
              as="h2"
              icon={History}
              title="No plans yet"
              description="Plans you generate and save appear here."
              action={
                <Link
                  to="/diet"
                  className="font-medium text-brand-700 hover:underline dark:text-brand-300"
                >
                  Go to the Diet Planner
                </Link>
              }
            />
          )}
          {plans.length > 0 && (
            <ul className="-mx-3 divide-y divide-border" aria-label="Diet plans">
              {plans.map((plan) => (
                <PlanRow key={plan.id} plan={plan} />
              ))}
            </ul>
          )}
          {history.hasNextPage && (
            <Button
              variant="outline"
              className="mt-4"
              loading={history.isFetchingNextPage}
              onClick={() => void history.fetchNextPage()}
            >
              Show more
            </Button>
          )}
        </CardContent>
      </Card>
    </>
  )
}
