import { useMutation } from '@tanstack/react-query'
import { ClipboardList, Pencil, Plus, Trash2, TriangleAlert, X } from 'lucide-react'
import { useState } from 'react'

import { AmountField } from '@/components/diary/AmountField'
import { FoodSearch } from '@/components/foods/FoodSearch'
import { Alert } from '@/components/ui/Alert'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { useDiaryRefresh } from '@/hooks/useDiaryRefresh'
import { useToast } from '@/hooks/useToast'
import { MEAL_LABELS, portionNote } from '@/lib/diet'
import { amountError, amountGrams, defaultAmount, macroLine, type Amount } from '@/lib/diary'
import { formatNumber } from '@/lib/format'
import { addDiaryEntry, copyPlanToDiary, deleteDiaryEntry } from '@/services/diary'
import type { Allergen, DiaryEntry, DiaryMeal, FoodSummary, LocalDate } from '@/types/api'

function EntryRow({ entry, onEdit }: { entry: DiaryEntry; onEdit: () => void }) {
  const toast = useToast()
  const refresh = useDiaryRefresh()
  const remove = useMutation({
    mutationFn: () => deleteDiaryEntry(entry.id),
    onSuccess: async () => {
      await refresh()
      toast.success(`Removed ${entry.food.name}`)
    },
    onError: (error) => toast.error(error.message),
  })
  const note = portionNote(entry.food, entry.quantity_g)

  return (
    <li className="flex items-start gap-3 py-3">
      <div className="min-w-0 flex-1">
        <p className="flex flex-wrap items-center gap-2 font-medium">
          {entry.food.name}
          {entry.food.is_own && <Badge tone="brand">Yours</Badge>}
        </p>
        <p className="text-sm text-muted tabular-nums">
          {formatNumber(entry.quantity_g)} g{note ? ` · ${note}` : ''}
        </p>
        <p className="mt-0.5 text-sm text-muted tabular-nums">
          <span className="font-medium text-foreground">
            {formatNumber(entry.nutrients.kcal, 0)} kcal
          </span>{' '}
          · {macroLine(entry.nutrients)}
        </p>
        {entry.warnings.length > 0 && (
          <ul className="mt-1.5 flex flex-wrap gap-1.5">
            {entry.warnings.map((warning) => (
              <li key={warning}>
                <Badge tone="warning" icon={TriangleAlert} className="whitespace-normal">
                  {warning}
                </Badge>
              </li>
            ))}
          </ul>
        )}
      </div>
      <Button
        variant="ghost"
        size="icon"
        icon={Pencil}
        aria-label={`Change ${entry.food.name}`}
        onClick={onEdit}
      />
      <Button
        variant="ghost"
        size="icon"
        icon={Trash2}
        aria-label={`Remove ${entry.food.name}`}
        loading={remove.isPending}
        onClick={() => remove.mutate()}
      />
    </li>
  )
}

interface AddFoodProps {
  date: LocalDate
  meal: DiaryMeal
  warnAllergens?: readonly Allergen[]
  onDone: () => void
}

function AddFood({ date, meal, warnAllergens, onDone }: AddFoodProps) {
  const toast = useToast()
  const refresh = useDiaryRefresh()
  const label = MEAL_LABELS[meal.meal_type].toLowerCase()
  const [food, setFood] = useState<FoodSummary | null>(null)
  const [amount, setAmount] = useState<Amount>({ value: '', unit: 'g' })
  const [tried, setTried] = useState(false)
  const add = useMutation({
    mutationFn: ({ chosen, grams }: { chosen: FoodSummary; grams: number }) =>
      addDiaryEntry({
        entry_date: date,
        meal_type: meal.meal_type,
        food_id: chosen.id,
        quantity_g: grams,
      }),
    onSuccess: async (entry) => {
      await refresh()
      toast.success(`Added ${entry.food.name} to ${label}`)
      onDone()
    },
  })

  if (!food) {
    return (
      <div className="mt-3 space-y-2">
        <FoodSearch
          label={`Add a food to ${label}`}
          warnAllergens={warnAllergens}
          onSelect={(chosen) => {
            setFood(chosen)
            setAmount(defaultAmount(chosen))
          }}
        />
        <Button variant="ghost" size="sm" icon={X} onClick={onDone}>
          Cancel
        </Button>
      </div>
    )
  }

  return (
    <form
      noValidate
      aria-label={`Add ${food.name} to ${label}`}
      className="mt-3 space-y-3 rounded-xl border border-border p-4"
      onSubmit={(event) => {
        event.preventDefault()
        setTried(true)
        const grams = amountGrams(food, amount)
        if (!amountError(food, amount) && grams !== null) add.mutate({ chosen: food, grams })
      }}
    >
      <p className="font-medium">{food.name}</p>
      <AmountField food={food} amount={amount} onChange={setAmount} showError={tried} />
      {add.isError && <Alert tone="danger">{add.error.message}</Alert>}
      <div className="flex flex-wrap gap-2">
        <Button type="submit" size="sm" icon={Plus} loading={add.isPending}>
          Add to {label}
        </Button>
        <Button variant="ghost" size="sm" onClick={() => setFood(null)}>
          Choose another food
        </Button>
        <Button variant="ghost" size="sm" icon={X} onClick={onDone}>
          Cancel
        </Button>
      </div>
    </form>
  )
}

interface DiaryMealCardProps {
  date: LocalDate
  meal: DiaryMeal
  /** The calories the saved plan gives this meal, when it has the meal. */
  planKcal: number | null
  warnAllergens?: readonly Allergen[]
  onEdit: (entry: DiaryEntry) => void
}

/** One meal of a diary day: what was logged, a search to add a food, and the saved plan's
 * version of the meal in one click. */
export function DiaryMealCard({ date, meal, planKcal, warnAllergens, onEdit }: DiaryMealCardProps) {
  const toast = useToast()
  const refresh = useDiaryRefresh()
  const [adding, setAdding] = useState(false)
  const label = MEAL_LABELS[meal.meal_type]
  const fromPlan = useMutation({
    mutationFn: () => copyPlanToDiary(date, meal.meal_type),
    onSuccess: async (result) => {
      await refresh()
      toast.success(
        `Added your plan’s ${label.toLowerCase()} (${result.added} food${result.added === 1 ? '' : 's'})`,
      )
    },
    onError: (error) => toast.error(error.message),
  })

  return (
    <Card>
      <CardHeader
        as="h3"
        title={label}
        action={
          <p className="text-sm tabular-nums">
            <span className="font-semibold">{formatNumber(meal.totals.kcal, 0)}</span>
            <span className="text-muted"> kcal</span>
          </p>
        }
      />
      <CardContent className="pt-1">
        {meal.entries.length > 0 ? (
          <ul className="divide-y divide-border" aria-label={`${label} entries`}>
            {meal.entries.map((entry) => (
              <EntryRow key={entry.id} entry={entry} onEdit={() => onEdit(entry)} />
            ))}
          </ul>
        ) : (
          <p className="py-1 text-sm text-muted">Nothing logged yet.</p>
        )}
        {adding ? (
          <AddFood
            date={date}
            meal={meal}
            warnAllergens={warnAllergens}
            onDone={() => setAdding(false)}
          />
        ) : (
          <div className="mt-2 flex flex-wrap gap-1">
            <Button variant="ghost" size="sm" icon={Plus} onClick={() => setAdding(true)}>
              Add a food
            </Button>
            {planKcal !== null && (
              <Button
                variant="ghost"
                size="sm"
                icon={ClipboardList}
                loading={fromPlan.isPending}
                title={`Log the ${label.toLowerCase()} of your saved plan`}
                onClick={() => fromPlan.mutate()}
              >
                Add from your plan ({formatNumber(planKcal, 0)} kcal)
              </Button>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  )
}
