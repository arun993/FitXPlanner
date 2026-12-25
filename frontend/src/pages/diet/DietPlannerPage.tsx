import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { History, RefreshCw, Salad, Sparkles } from 'lucide-react'
import { Link } from 'react-router'

import { BestValueCard } from '@/components/diet/BestValueCard'
import { HowPlansWork } from '@/components/diet/HowPlansWork'
import { PlanView } from '@/components/diet/PlanView'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { buttonVariants } from '@/components/ui/button-variants'
import { Card } from '@/components/ui/Card'
import { EmptyState } from '@/components/ui/EmptyState'
import { PageHeader } from '@/components/ui/PageHeader'
import { Skeleton } from '@/components/ui/Skeleton'
import { getSection } from '@/config/sections'
import { useToast } from '@/hooks/useToast'
import { planVersion } from '@/lib/diet'
import { CURRENT_PLAN_QUERY_KEY, DIET_QUERY_KEY, planQueryKey } from '@/lib/queryKeys'
import { ApiError } from '@/services/api'
import { generatePlan, getCurrentPlan } from '@/services/diet'

const SECTION = getSection('diet')

export default function DietPlannerPage() {
  const queryClient = useQueryClient()
  const toast = useToast()
  const current = useQuery({
    queryKey: CURRENT_PLAN_QUERY_KEY,
    queryFn: ({ signal }) => getCurrentPlan(signal),
  })
  const generate = useMutation({
    mutationFn: () => generatePlan(),
    onSuccess: (plan) => {
      queryClient.setQueryData(CURRENT_PLAN_QUERY_KEY, plan)
      queryClient.setQueryData(planQueryKey(plan.id), plan)
      void queryClient.invalidateQueries({ queryKey: DIET_QUERY_KEY, refetchType: 'inactive' })
      toast.success('Your new plan is ready')
    },
  })
  const noPlan = current.error instanceof ApiError && current.error.status === 404

  return (
    <>
      <PageHeader
        title={SECTION.label}
        description={SECTION.summary}
        actions={
          <Link to="/diet/history" className={buttonVariants({ variant: 'outline' })}>
            <History className="size-4" aria-hidden />
            Previous plans
          </Link>
        }
      />
      <div className="space-y-6">
        {generate.isError && (
          <Alert tone="danger" title="No plan could be made">
            {generate.error.message}
          </Alert>
        )}
        {current.isPending && (
          <div className="space-y-6" aria-busy="true">
            <span className="sr-only">Loading your plan</span>
            <Skeleton className="h-24 w-full rounded-card" />
            <Skeleton className="h-72 w-full rounded-card" />
          </div>
        )}
        {noPlan && (
          <Card>
            <EmptyState
              icon={Salad}
              title="No diet plan yet"
              description="FitPlanner builds a day of Indian meals that meets your calories and protein within your budget, using foods you can eat."
              action={
                <Button
                  icon={Sparkles}
                  loading={generate.isPending}
                  onClick={() => generate.mutate()}
                >
                  Generate my plan
                </Button>
              }
            />
          </Card>
        )}
        {current.isError && !noPlan && (
          <Alert tone="danger" title="Your plan could not be loaded">
            <p>{current.error.message}</p>
            <Button
              variant="outline"
              size="sm"
              icon={RefreshCw}
              className="mt-3"
              onClick={() => void current.refetch()}
            >
              Try again
            </Button>
          </Alert>
        )}
        {current.data && (
          <PlanView
            // A new or saved plan starts a fresh editor.
            key={planVersion(current.data)}
            plan={current.data}
            onGenerate={() => generate.mutate()}
            generating={generate.isPending}
          />
        )}
        <div className="grid gap-6 lg:grid-cols-2">
          <BestValueCard />
          <HowPlansWork />
        </div>
      </div>
    </>
  )
}
