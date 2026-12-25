import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Pencil, RefreshCw, Save, Star, Trash2 } from 'lucide-react'
import { useState } from 'react'

import { FoodSwapDialog } from '@/components/diet/FoodSwapDialog'
import { MealCard } from '@/components/diet/MealCard'
import { MealOptionsDialog } from '@/components/diet/MealOptionsDialog'
import { PlanSummary } from '@/components/diet/PlanSummary'
import { Alert } from '@/components/ui/Alert'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Card, CardContent } from '@/components/ui/Card'
import { Input } from '@/components/ui/Input'
import { Modal } from '@/components/ui/Modal'
import { useToast } from '@/hooks/useToast'
import {
  addNutrients,
  hasErrors,
  mealCost,
  mealsSignature,
  mealTotals,
  newEditableItem,
  planToEditable,
  toUpdate,
  type EditableMeal,
} from '@/lib/diet'
import { DIET_CLASS_LABELS } from '@/lib/foods'
import { formatDate, formatNumber, formatRupees } from '@/lib/format'
import {
  CURRENT_PLAN_QUERY_KEY,
  DIET_QUERY_KEY,
  planQueryKey,
  PROFILE_QUERY_KEY,
} from '@/lib/queryKeys'
import { deletePlan, updatePlan } from '@/services/diet'
import { getFood } from '@/services/foods'
import { getProfile } from '@/services/profile'
import type { DietPlan, FoodSummary, MealType, PlanStatus } from '@/types/api'

function StatusBadge({ plan }: { plan: DietPlan }) {
  if (plan.status === 'draft') return <Badge tone="warning">Not saved yet</Badge>
  if (plan.is_active)
    return (
      <Badge tone="brand" icon={Star}>
        Current plan
      </Badge>
    )
  return <Badge>Saved</Badge>
}

interface PlanViewProps {
  plan: DietPlan
  /** Generate a new plan (the Diet Planner page only). */
  onGenerate?: () => void
  generating?: boolean
  onDeleted?: () => void
}

/**
 * A diet plan with editable grams. Totals update as the user types (per 100 g × grams);
 * changes are kept on the page until the user saves them.
 */
export function PlanView({ plan, onGenerate, generating = false, onDeleted }: PlanViewProps) {
  const queryClient = useQueryClient()
  const toast = useToast()
  const profile = useQuery({
    queryKey: PROFILE_QUERY_KEY,
    queryFn: ({ signal }) => getProfile(signal),
  })
  const [meals, setMeals] = useState<EditableMeal[]>(() => planToEditable(plan))
  const [original] = useState(() => mealsSignature(planToEditable(plan)))
  const [renaming, setRenaming] = useState(false)
  const [newName, setNewName] = useState(plan.name)
  const [confirm, setConfirm] = useState<'generate' | 'delete' | null>(null)
  const [swapping, setSwapping] = useState<{ id: number; name: string } | null>(null)
  const [mealOptions, setMealOptions] = useState<MealType | null>(null)

  const dirty = mealsSignature(meals) !== original
  const invalid = hasErrors(meals)
  const totals = addNutrients(meals.map(mealTotals))
  const cost = meals.reduce((sum, meal) => sum + mealCost(meal), 0)

  const save = useMutation({
    mutationFn: (changes: { name?: string; status: PlanStatus; is_active: boolean }) =>
      updatePlan(plan.id, toUpdate(plan, meals, changes)),
    onSuccess: (saved, changes) => {
      queryClient.setQueryData(planQueryKey(saved.id), saved)
      void queryClient.invalidateQueries({ queryKey: DIET_QUERY_KEY })
      setRenaming(false)
      if (changes.name !== undefined) toast.success('Plan renamed')
      else if (changes.is_active && !plan.is_active) toast.success('Saved as your current plan')
      else toast.success('Plan saved')
    },
    onError: (error) => toast.error('The plan could not be saved', { description: error.message }),
  })
  const remove = useMutation({
    mutationFn: () => deletePlan(plan.id),
    onSuccess: () => {
      setConfirm(null)
      queryClient.removeQueries({ queryKey: planQueryKey(plan.id) })
      void queryClient.invalidateQueries({ queryKey: DIET_QUERY_KEY })
      toast.success('Plan deleted')
      onDeleted?.()
    },
  })

  /** A meal or food was replaced on the server: show the new plan everywhere. */
  function replaced(next: DietPlan) {
    setSwapping(null)
    setMealOptions(null)
    queryClient.setQueryData(planQueryKey(next.id), next)
    queryClient.setQueryData<DietPlan>(CURRENT_PLAN_QUERY_KEY, (old) =>
      old?.id === next.id ? next : old,
    )
    void queryClient.invalidateQueries({ queryKey: DIET_QUERY_KEY, refetchType: 'inactive' })
  }

  function updateMeal(index: number, meal: EditableMeal) {
    setMeals((current) => current.map((row, i) => (i === index ? meal : row)))
  }

  async function addFood(index: number, food: FoodSummary) {
    const item = newEditableItem(food, null)
    updateMeal(index, { ...meals[index], items: [...meals[index].items, item] })
    // The search result has no price; the food's details do.
    const detail = await getFood(food.id).catch(() => null)
    const costPer100g = detail?.cost?.per_100g_inr ?? null
    setMeals((current) =>
      current.map((meal) => ({
        ...meal,
        items: meal.items.map((row) => (row.key === item.key ? { ...row, costPer100g } : row)),
      })),
    )
  }

  const keep = { status: plan.status, is_active: plan.is_active }
  const targets = plan.targets
  let state = 'Saved plan.'
  if (dirty) state = 'You have unsaved changes.'
  else if (plan.status === 'draft') state = 'This plan is not saved yet.'
  else if (plan.is_active) state = 'This is the plan you follow now.'

  return (
    <div className="space-y-6">
      <Card>
        <CardContent className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-lg font-semibold tracking-tight">{plan.name}</h2>
              <StatusBadge plan={plan} />
            </div>
            <p className="mt-1 text-sm text-muted">
              Made on {formatDate(plan.created_at)} for {formatNumber(targets.kcal, 0)} kcal,{' '}
              {formatNumber(targets.protein_g, 0)} g protein and{' '}
              {formatRupees(targets.daily_budget_inr)} a day (
              {DIET_CLASS_LABELS[targets.diet_preference].toLowerCase()}).
            </p>
          </div>
          <div className="flex shrink-0 gap-1">
            <Button variant="ghost" size="sm" icon={Pencil} onClick={() => setRenaming(true)}>
              Rename
            </Button>
            <Button variant="ghost" size="sm" icon={Trash2} onClick={() => setConfirm('delete')}>
              Delete
            </Button>
          </div>
        </CardContent>
      </Card>

      {!dirty && plan.warnings.length > 0 && (
        <div className="space-y-2">
          {plan.warnings.map((warning) => (
            <Alert key={warning.code} tone={warning.severity === 'caution' ? 'warning' : 'info'}>
              {warning.message}
            </Alert>
          ))}
        </div>
      )}

      {dirty && (
        <p className="text-sm text-muted">
          Save or discard your changes to compare other foods and meals.
        </p>
      )}

      <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_20rem]">
        <div className="min-w-0 space-y-6">
          {meals.map((meal, index) => (
            <MealCard
              key={meal.mealType}
              meal={meal}
              warnAllergens={profile.data?.allergies}
              onChange={(next) => updateMeal(index, next)}
              onAddFood={(food) => void addFood(index, food)}
              locked={dirty}
              onReplaceFood={(item) =>
                item.id !== null && setSwapping({ id: item.id, name: item.food.name })
              }
              onOtherMeals={() => setMealOptions(meal.mealType)}
            />
          ))}
        </div>
        {/* First on phones, so the totals are seen before five meals of detail. */}
        <div className="order-first xl:sticky xl:top-24 xl:order-last xl:self-start">
          <PlanSummary totals={totals} cost={cost} targets={targets} editing={dirty} />
        </div>
      </div>

      <div className="sticky bottom-0 -mx-4 flex flex-wrap items-center justify-end gap-3 border-t border-border bg-background/90 px-4 py-3 backdrop-blur-md sm:mx-0 sm:rounded-xl sm:border">
        <p className="mr-auto text-sm text-muted" aria-live="polite">
          {state}
        </p>
        {dirty && (
          <Button variant="ghost" onClick={() => setMeals(planToEditable(plan))}>
            Discard
          </Button>
        )}
        {onGenerate && (
          <Button
            variant="outline"
            icon={RefreshCw}
            loading={generating}
            onClick={() =>
              dirty || plan.status === 'draft' ? setConfirm('generate') : onGenerate()
            }
          >
            Generate a new plan
          </Button>
        )}
        {plan.status === 'draft' ? (
          <Button
            icon={Save}
            loading={save.isPending}
            disabled={invalid}
            onClick={() => save.mutate({ status: 'saved', is_active: true })}
          >
            Save plan
          </Button>
        ) : !plan.is_active ? (
          <Button
            icon={Star}
            loading={save.isPending}
            disabled={invalid}
            onClick={() => save.mutate({ status: 'saved', is_active: true })}
          >
            Make this my current plan
          </Button>
        ) : (
          <Button
            icon={Save}
            loading={save.isPending}
            disabled={!dirty || invalid}
            onClick={() => save.mutate(keep)}
          >
            Save changes
          </Button>
        )}
      </div>

      <FoodSwapDialog
        planId={plan.id}
        item={swapping}
        onClose={() => setSwapping(null)}
        onReplaced={replaced}
      />
      <MealOptionsDialog
        planId={plan.id}
        mealType={mealOptions}
        onClose={() => setMealOptions(null)}
        onReplaced={replaced}
      />

      <Modal
        open={renaming}
        onClose={() => setRenaming(false)}
        title="Rename plan"
        size="sm"
        footer={
          <>
            <Button variant="ghost" onClick={() => setRenaming(false)}>
              Cancel
            </Button>
            <Button
              loading={save.isPending}
              disabled={!newName.trim() || newName.trim().length > 120}
              onClick={() => save.mutate({ ...keep, name: newName.trim() })}
            >
              Rename
            </Button>
          </>
        }
      >
        <Input
          label="Plan name"
          value={newName}
          maxLength={120}
          onChange={(event) => setNewName(event.target.value)}
        />
        {dirty && (
          <p className="mt-3 text-sm text-muted">Your changes to the meals are saved too.</p>
        )}
      </Modal>

      <Modal
        open={confirm === 'generate'}
        onClose={() => setConfirm(null)}
        title="Generate a new plan?"
        description={
          plan.status === 'draft'
            ? 'The new plan replaces this unsaved one.'
            : 'Your changes to this plan are lost. The saved plan stays in your history.'
        }
        size="sm"
        footer={
          <>
            <Button variant="ghost" onClick={() => setConfirm(null)}>
              Keep this plan
            </Button>
            <Button
              icon={RefreshCw}
              onClick={() => {
                setConfirm(null)
                onGenerate?.()
              }}
            >
              Generate
            </Button>
          </>
        }
      >
        <p className="text-sm text-muted">Save this plan first if you want to come back to it.</p>
      </Modal>

      <Modal
        open={confirm === 'delete'}
        onClose={() => setConfirm(null)}
        title="Delete this plan?"
        description="It disappears from your history. This cannot be undone."
        size="sm"
        footer={
          <>
            <Button variant="ghost" onClick={() => setConfirm(null)}>
              Cancel
            </Button>
            <Button
              variant="danger"
              icon={Trash2}
              loading={remove.isPending}
              onClick={() => remove.mutate()}
            >
              Delete
            </Button>
          </>
        }
      >
        {remove.isError ? (
          <Alert tone="danger">{remove.error.message}</Alert>
        ) : (
          <p className="text-sm text-muted">{plan.name}</p>
        )}
      </Modal>
    </div>
  )
}
