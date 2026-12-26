import { useMutation, useQuery } from '@tanstack/react-query'

import { Alert } from '@/components/ui/Alert'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Modal } from '@/components/ui/Modal'
import { Skeleton } from '@/components/ui/Skeleton'
import { useToast } from '@/hooks/useToast'
import { cn } from '@/lib/cn'
import { formatChange, formatCostChange, MEAL_LABELS, portionNote } from '@/lib/diet'
import { formatNumber, formatRupees } from '@/lib/format'
import { DIET_QUERY_KEY } from '@/lib/queryKeys'
import { getMealOptions, replaceMeal } from '@/services/diet'
import type { DietPlan, MealOption, MealType } from '@/types/api'

interface MealOptionsDialogProps {
  planId: number
  mealType: MealType | null
  onClose: () => void
  onReplaced: (plan: DietPlan) => void
}

function OptionCard({
  option,
  current = false,
  busy = false,
  onUse,
}: {
  option: MealOption
  current?: boolean
  busy?: boolean
  onUse?: () => void
}) {
  const cheaper = option.change.cost_inr !== null && option.change.cost_inr < -0.5
  return (
    <section
      aria-label={current ? `Now: ${option.name}` : option.name}
      className={cn(
        'flex flex-col rounded-xl border border-border p-4',
        current && 'bg-surface-muted',
      )}
    >
      <h3 className="font-semibold">
        {option.name}
        {current && (
          <Badge className="ml-2 align-middle" tone="neutral">
            Now
          </Badge>
        )}
      </h3>
      <ul className="mt-2 flex-1 space-y-1 text-sm">
        {option.items.map((item) => {
          const note = portionNote(item.food, item.quantity_g)
          return (
            <li key={item.food.id} className="flex justify-between gap-3">
              <span className="min-w-0">{item.food.name}</span>
              <span className="shrink-0 text-muted tabular-nums">
                {formatNumber(item.quantity_g)} g{note?.startsWith('flour') ? ` (${note})` : ''}
              </span>
            </li>
          )
        })}
      </ul>
      <p className="mt-3 text-sm tabular-nums">
        <span className="font-semibold">{formatNumber(option.totals.kcal, 0)} kcal</span>
        <span className="text-muted">
          {' '}
          · {formatNumber(option.totals.protein_g)} g protein · {formatRupees(option.cost_inr)}
        </span>
      </p>
      {!current && (
        <p className="mt-1 text-xs text-muted">
          {formatChange(option.change.kcal, 'kcal')} ·{' '}
          {formatChange(option.change.protein_g, 'g protein', 1)} ·{' '}
          <span className={cn(cheaper && 'font-medium text-brand-700 dark:text-brand-300')}>
            {formatCostChange(option.change.cost_inr)}
          </span>
        </p>
      )}
      {onUse && (
        <Button
          size="sm"
          variant="secondary"
          className="mt-3 self-start"
          loading={busy}
          onClick={onUse}
        >
          Use this meal
        </Button>
      )}
    </section>
  )
}

/** The meal now and other meals for the same slot, side by side. */
export function MealOptionsDialog({
  planId,
  mealType,
  onClose,
  onReplaced,
}: MealOptionsDialogProps) {
  const toast = useToast()
  const options = useQuery({
    queryKey: [...DIET_QUERY_KEY, 'plan', planId, 'meal-options', mealType],
    queryFn: ({ signal }) => getMealOptions(planId, mealType ?? 'breakfast', signal),
    enabled: mealType !== null,
  })
  const replace = useMutation({
    mutationFn: (option: MealOption) =>
      replaceMeal(planId, mealType ?? 'breakfast', option.template_key ?? ''),
    onSuccess: (plan, option) => {
      toast.success(`${MEAL_LABELS[mealType ?? 'breakfast']}: ${option.name}`)
      onReplaced(plan)
    },
  })
  const label = mealType ? MEAL_LABELS[mealType].toLowerCase() : 'meal'
  const data = options.data

  return (
    <Modal
      open={mealType !== null}
      onClose={onClose}
      title={`Other ${label} options`}
      description="Each option is sized for this meal's calories and what the rest of your day still needs. Costs are estimates."
      size="lg"
    >
      {options.isPending && <Skeleton className="h-60 w-full" />}
      {options.isError && <Alert tone="danger">{options.error.message}</Alert>}
      {replace.isError && (
        <Alert tone="danger" className="mb-3">
          {replace.error.message}
        </Alert>
      )}
      {data && (
        <div className="grid gap-3 sm:grid-cols-2">
          <OptionCard option={data.current} current />
          {data.options.map((option) => (
            <OptionCard
              key={option.template_key}
              option={option}
              busy={replace.isPending && replace.variables?.template_key === option.template_key}
              onUse={() => replace.mutate(option)}
            />
          ))}
        </div>
      )}
      {data && data.options.length === 0 && (
        <p className="mt-3 text-sm text-muted">No other {label} fits your diet and allergies.</p>
      )}
    </Modal>
  )
}
