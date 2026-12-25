import { useMutation, useQuery } from '@tanstack/react-query'
import { ArrowLeftRight } from 'lucide-react'

import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Modal } from '@/components/ui/Modal'
import { Skeleton } from '@/components/ui/Skeleton'
import { useToast } from '@/hooks/useToast'
import { cn } from '@/lib/cn'
import { formatChange, formatCostChange, portionNote } from '@/lib/diet'
import { formatNumber, formatRupees } from '@/lib/format'
import { DIET_QUERY_KEY } from '@/lib/queryKeys'
import { getFoodAlternatives, replaceFood } from '@/services/diet'
import type { DietPlan, FoodAlternative } from '@/types/api'

const MATCH_TEXT = {
  protein: 'Each option gives about the same protein',
  kcal: 'Each option gives about the same energy',
  weight: 'Each option is the same weight',
} as const

interface FoodSwapDialogProps {
  planId: number
  item: { id: number; name: string } | null
  onClose: () => void
  onReplaced: (plan: DietPlan) => void
}

function Row({
  option,
  current = false,
  onUse,
  busy,
}: {
  option: FoodAlternative
  current?: boolean
  onUse?: () => void
  busy?: boolean
}) {
  const note = portionNote(option.food, option.quantity_g)
  const cheaper = option.change.cost_inr !== null && option.change.cost_inr < -0.5
  return (
    <tr className={cn(current && 'bg-surface-muted')}>
      <th scope="row" className="py-2.5 pr-3 pl-2 text-left font-medium">
        {option.food.name}
        {current && <span className="ml-2 text-xs font-normal text-muted">now</span>}
        <span className="block text-xs font-normal text-muted">
          {formatNumber(option.quantity_g)} g{note ? ` · ${note}` : ''}
        </span>
        {/* Phones show energy and protein here, so cost and Use stay in view. */}
        <span className="mt-1 block text-xs font-normal text-muted tabular-nums sm:hidden">
          {formatNumber(option.nutrients.kcal, 0)} kcal · {formatNumber(option.nutrients.protein_g)}{' '}
          g protein
          {!current && (
            <span className="block">
              {formatChange(option.change.kcal, 'kcal')} ·{' '}
              {formatChange(option.change.protein_g, 'g', 1)} protein
            </span>
          )}
        </span>
      </th>
      <td className="hidden px-3 py-2.5 text-right tabular-nums sm:table-cell">
        {formatNumber(option.nutrients.kcal, 0)} kcal
        {!current && (
          <span className="block text-xs text-muted">
            {formatChange(option.change.kcal, 'kcal')}
          </span>
        )}
      </td>
      <td className="hidden px-3 py-2.5 text-right tabular-nums sm:table-cell">
        {formatNumber(option.nutrients.protein_g)} g
        {!current && (
          <span className="block text-xs text-muted">
            {formatChange(option.change.protein_g, 'g', 1)}
          </span>
        )}
      </td>
      <td className="px-3 py-2.5 text-right tabular-nums">
        {option.cost_inr === null ? 'No price' : formatRupees(option.cost_inr)}
        {!current && (
          <span
            className={cn(
              'block text-xs',
              cheaper ? 'font-medium text-brand-700 dark:text-brand-300' : 'text-muted',
            )}
          >
            {formatCostChange(option.change.cost_inr)}
          </span>
        )}
      </td>
      <td className="py-2.5 pr-2 pl-3 text-right">
        {onUse && (
          <Button
            size="sm"
            variant="secondary"
            loading={busy}
            onClick={onUse}
            aria-label={`Use ${option.food.name}`}
          >
            Use
          </Button>
        )}
      </td>
    </tr>
  )
}

/** Side-by-side comparison of foods that could replace one food in a meal. */
export function FoodSwapDialog({ planId, item, onClose, onReplaced }: FoodSwapDialogProps) {
  const toast = useToast()
  const alternatives = useQuery({
    queryKey: [...DIET_QUERY_KEY, 'plan', planId, 'alternatives', item?.id],
    queryFn: ({ signal }) => getFoodAlternatives(planId, item?.id ?? 0, signal),
    enabled: item !== null,
  })
  const replace = useMutation({
    mutationFn: (option: FoodAlternative) => replaceFood(planId, item?.id ?? 0, option.food.id),
    onSuccess: (plan, option) => {
      toast.success(`${item?.name ?? 'Food'} replaced with ${option.food.name}`)
      onReplaced(plan)
    },
  })
  const data = alternatives.data

  return (
    <Modal
      open={item !== null}
      onClose={onClose}
      title={`Replace ${item?.name ?? 'food'}`}
      description={
        data
          ? `${MATCH_TEXT[data.match_by]} as ${formatNumber(data.current.quantity_g)} g of ${data.current.food.name.toLowerCase()}. Cheapest first; costs are estimates.`
          : undefined
      }
      size="lg"
    >
      {alternatives.isPending && <Skeleton className="h-40 w-full" />}
      {alternatives.isError && <Alert tone="danger">{alternatives.error.message}</Alert>}
      {replace.isError && (
        <Alert tone="danger" className="mb-3">
          {replace.error.message}
        </Alert>
      )}
      {data && data.alternatives.length === 0 && (
        <p className="text-sm text-muted">
          No other food you can eat fits this place in the meal. You can still change its grams.
        </p>
      )}
      {data && data.alternatives.length > 0 && (
        <div className="-mx-2 overflow-x-auto">
          <table className="w-full text-sm">
            <caption className="sr-only">Foods that could replace {item?.name}</caption>
            <thead>
              <tr className="text-xs text-muted">
                <th scope="col" className="py-1 pl-2 text-left font-medium">
                  Food
                </th>
                <th scope="col" className="hidden px-3 py-1 text-right font-medium sm:table-cell">
                  Energy
                </th>
                <th scope="col" className="hidden px-3 py-1 text-right font-medium sm:table-cell">
                  Protein
                </th>
                <th scope="col" className="px-3 py-1 text-right font-medium">
                  Estimated cost
                </th>
                <th scope="col" className="py-1 pr-2">
                  <span className="sr-only">Choose</span>
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              <Row option={data.current} current />
              {data.alternatives.map((option) => (
                <Row
                  key={option.food.id}
                  option={option}
                  busy={replace.isPending && replace.variables?.food.id === option.food.id}
                  onUse={() => replace.mutate(option)}
                />
              ))}
            </tbody>
          </table>
        </div>
      )}
      <p className="mt-4 flex items-center gap-2 text-xs text-muted">
        <ArrowLeftRight className="size-3.5" aria-hidden />
        The rest of the meal stays as it is.
      </p>
    </Modal>
  )
}
