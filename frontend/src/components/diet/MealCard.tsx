import { ArrowLeftRight, Plus, Shuffle, TriangleAlert, X } from 'lucide-react'
import { useId, useState } from 'react'

import { FoodSearch } from '@/components/foods/FoodSearch'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { controlClasses } from '@/components/ui/field-utils'
import { cn } from '@/lib/cn'
import {
  itemCost,
  itemNutrients,
  MEAL_LABELS,
  mealCost,
  mealTotals,
  portionNote,
  quantityError,
  type EditableItem,
  type EditableMeal,
} from '@/lib/diet'
import { formatNumber, formatRupees } from '@/lib/format'
import type { Allergen, FoodSummary } from '@/types/api'

interface ItemRowProps {
  item: EditableItem
  canRemove: boolean
  onChange: (quantity: string) => void
  onRemove: () => void
  /** Compare foods that could take this one's place; absent while edits are unsaved. */
  onReplace?: () => void
}

function ItemRow({ item, canRemove, onChange, onRemove, onReplace }: ItemRowProps) {
  const inputId = useId()
  const error = quantityError(item.quantity)
  const nutrients = itemNutrients(item)
  const cost = itemCost(item)
  const note = error ? null : portionNote(item.food, Number(item.quantity))

  return (
    <li className="py-3">
      <div className="flex items-start gap-3">
        <div className="min-w-0 flex-1">
          <label htmlFor={inputId} className="flex flex-wrap items-center gap-2 font-medium">
            {item.food.name}
            {item.food.is_own && <Badge tone="brand">Yours</Badge>}
          </label>
          {note && <p className="text-xs text-muted">{note}</p>}
          {item.warnings.length > 0 && (
            <ul className="mt-1.5 flex flex-wrap gap-1.5">
              {item.warnings.map((warning) => (
                <li key={warning}>
                  <Badge tone="warning" icon={TriangleAlert} className="whitespace-normal">
                    {warning}
                  </Badge>
                </li>
              ))}
            </ul>
          )}
        </div>
        <div className="relative shrink-0">
          <input
            id={inputId}
            inputMode="decimal"
            value={item.quantity}
            aria-invalid={error ? true : undefined}
            aria-describedby={error ? `${inputId}-error` : undefined}
            onChange={(event) => onChange(event.target.value)}
            className={cn(controlClasses, 'w-24 pr-7 text-right tabular-nums')}
          />
          <span className="pointer-events-none absolute inset-y-0 right-2.5 flex items-center text-sm text-muted">
            g
          </span>
        </div>
        <Button
          variant="ghost"
          size="icon"
          icon={ArrowLeftRight}
          aria-label={`Replace ${item.food.name}`}
          title={onReplace ? 'Compare foods that could replace it' : 'Save your changes first'}
          disabled={!onReplace}
          onClick={onReplace}
        />
        <Button
          variant="ghost"
          size="icon"
          icon={X}
          aria-label={`Remove ${item.food.name}`}
          disabled={!canRemove}
          onClick={onRemove}
        />
      </div>
      {error ? (
        <p
          id={`${inputId}-error`}
          className="mt-1 text-right text-sm text-red-600 dark:text-red-400"
        >
          {error}
        </p>
      ) : (
        <p className="mt-1 flex flex-wrap gap-x-4 gap-y-0.5 text-sm text-muted tabular-nums">
          <span className="font-medium text-foreground">
            {formatNumber(nutrients.kcal, 0)} kcal
          </span>
          <span>Protein {formatNumber(nutrients.protein_g)} g</span>
          <span>Carbs {formatNumber(nutrients.carbs_g)} g</span>
          <span>Fat {formatNumber(nutrients.fat_g)} g</span>
          <span>{cost === null ? 'No price' : `Estimated ${formatRupees(cost)}`}</span>
        </p>
      )}
    </li>
  )
}

interface MealCardProps {
  meal: EditableMeal
  warnAllergens?: readonly Allergen[]
  onChange: (meal: EditableMeal) => void
  onAddFood: (food: FoodSummary) => void
  /** Swapping needs the saved plan, so it is offered only without unsaved edits. */
  locked: boolean
  onReplaceFood: (item: EditableItem) => void
  onOtherMeals: () => void
}

/** One meal of a plan: its foods with editable grams, a search to add a food, and ways to
 * swap a food or the whole meal. */
export function MealCard({
  meal,
  warnAllergens,
  onChange,
  onAddFood,
  locked,
  onReplaceFood,
  onOtherMeals,
}: MealCardProps) {
  const [adding, setAdding] = useState(false)
  const totals = mealTotals(meal)
  const label = MEAL_LABELS[meal.mealType]

  return (
    <Card>
      <CardHeader
        as="h3"
        title={label}
        description={meal.name}
        action={
          <p className="text-right text-sm tabular-nums">
            <span className="font-semibold">{formatNumber(totals.kcal, 0)}</span>
            <span className="text-muted"> of {formatNumber(meal.targetKcal, 0)} kcal</span>
            <span className="block text-xs text-muted">
              Estimated {formatRupees(mealCost(meal))}
            </span>
          </p>
        }
      />
      <CardContent className="pt-2">
        <ul className="divide-y divide-border" aria-label={`${label} foods`}>
          {meal.items.map((item) => (
            <ItemRow
              key={item.key}
              item={item}
              canRemove={meal.items.length > 1}
              onChange={(quantity) =>
                onChange({
                  ...meal,
                  items: meal.items.map((row) =>
                    row.key === item.key ? { ...row, quantity } : row,
                  ),
                })
              }
              onRemove={() =>
                onChange({ ...meal, items: meal.items.filter((row) => row.key !== item.key) })
              }
              onReplace={locked || item.id === null ? undefined : () => onReplaceFood(item)}
            />
          ))}
        </ul>
        <div className="mt-2 flex flex-wrap gap-1">
          {!adding && (
            <Button variant="ghost" size="sm" icon={Plus} onClick={() => setAdding(true)}>
              Add a food
            </Button>
          )}
          <Button
            variant="ghost"
            size="sm"
            icon={Shuffle}
            disabled={locked}
            title={locked ? 'Save your changes first' : undefined}
            onClick={onOtherMeals}
          >
            Other meals
          </Button>
        </div>
        {adding && (
          <div className="mt-3">
            <FoodSearch
              label={`Add a food to ${label.toLowerCase()}`}
              excludeIds={meal.items.map((item) => item.food.id)}
              warnAllergens={warnAllergens}
              onSelect={(food) => {
                onAddFood(food)
                setAdding(false)
              }}
            />
          </div>
        )}
      </CardContent>
    </Card>
  )
}
