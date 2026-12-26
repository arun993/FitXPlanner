import { useQuery } from '@tanstack/react-query'
import { ArrowLeft } from 'lucide-react'
import { Link, useNavigate, useParams } from 'react-router'

import { PlanView } from '@/components/diet/PlanView'
import { Alert } from '@/components/ui/Alert'
import { PageHeader } from '@/components/ui/PageHeader'
import { Skeleton } from '@/components/ui/Skeleton'
import { planVersion } from '@/lib/diet'
import { planQueryKey } from '@/lib/queryKeys'
import { getPlan } from '@/services/diet'

/** One plan from the history, at /diet/plans/:planId. */
export default function DietPlanPage() {
  const { planId } = useParams()
  const navigate = useNavigate()
  const id = Number(planId)
  const plan = useQuery({
    queryKey: planQueryKey(id),
    queryFn: ({ signal }) => getPlan(id, signal),
    enabled: Number.isInteger(id),
  })

  return (
    <>
      <Link
        to="/diet/history"
        className="mb-4 inline-flex items-center gap-1.5 text-sm font-medium text-muted hover:text-foreground"
      >
        <ArrowLeft className="size-4" aria-hidden />
        Previous plans
      </Link>
      <PageHeader title="Diet plan" documentTitle={plan.data?.name ?? 'Diet plan'} />
      {(plan.isError || !Number.isInteger(id)) && (
        <Alert tone="danger" title="This plan could not be opened">
          {plan.error?.message ?? 'Diet plan not found.'}{' '}
          <Link to="/diet/history" className="font-medium underline">
            See your plans
          </Link>
        </Alert>
      )}
      {plan.isPending && Number.isInteger(id) && <Skeleton className="h-96 w-full rounded-card" />}
      {plan.data && (
        <PlanView
          key={planVersion(plan.data)}
          plan={plan.data}
          onDeleted={() => void navigate('/diet/history', { replace: true })}
        />
      )}
    </>
  )
}
