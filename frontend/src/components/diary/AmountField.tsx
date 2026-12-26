import { useId } from 'react'

import { controlClasses } from '@/components/ui/field-utils'
import { hasServing } from '@/lib/calculator'
import { cn } from '@/lib/cn'
import { portionNote } from '@/lib/diet'
import { amountError, amountGrams, macroLine, nutrientsFor, type Amount } from '@/lib/diary'
import { formatNumber } from '@/lib/format'
import { servingLabel } from '@/lib/foods'
import type { FoodSummary } from '@/types/api'

interface AmountFieldProps {
  food: FoodSummary
  amount: Amount
  onChange: (amount: Amount) => void
  /** Show the error only after the user has tried to save. */
  showError?: boolean
}

/** How much of a food: grams, or servings when the food has a household measure, with the
 * nutrients that amount gives. */
export function AmountField({ food, amount, onChange, showError = true }: AmountFieldProps) {
  const id = useId()
  const error = amountError(food, amount)
  const grams = amountGrams(food, amount)
  const note = !error && grams !== null ? portionNote(food, grams) : null
  const nutrients = !error && grams !== null ? nutrientsFor(food, grams) : null
  const servings = hasServing(food)

  return (
    <div className="space-y-1.5">
      <label htmlFor={id} className="block text-sm font-medium">
        Amount
      </label>
      <div className="flex gap-2">
        <input
          id={id}
          inputMode="decimal"
          value={amount.value}
          aria-invalid={showError && error ? true : undefined}
          aria-describedby={`${id}-message`}
          onChange={(event) => onChange({ ...amount, value: event.target.value })}
          className={cn(controlClasses, 'w-28 text-right tabular-nums')}
        />
        {servings ? (
          <select
            aria-label="Unit"
            value={amount.unit}
            onChange={(event) => {
              const unit = event.target.value as Amount['unit']
              // Keep the same quantity when switching between grams and servings.
              const value =
                grams === null
                  ? amount.value
                  : unit === 'g'
                    ? String(grams)
                    : String(Math.round((grams / food.serving_size_g) * 100) / 100)
              onChange({ unit, value })
            }}
            className={cn(controlClasses, 'w-auto')}
          >
            <option value="serving">× {servingLabel(food)}</option>
            <option value="g">grams</option>
          </select>
        ) : (
          <span className="self-center text-sm text-muted">grams (or ml)</span>
        )}
      </div>
      <p
        id={`${id}-message`}
        aria-live="polite"
        className={cn(
          'text-sm',
          showError && error ? 'text-red-600 dark:text-red-400' : 'text-muted tabular-nums',
        )}
      >
        {error ? (
          showError ? (
            error
          ) : null
        ) : nutrients && grams !== null ? (
          <>
            <span className="font-medium text-foreground">
              {formatNumber(nutrients.kcal, 0)} kcal
            </span>{' '}
            for {formatNumber(grams)} g{note ? ` (${note})` : ''} · {macroLine(nutrients)}
          </>
        ) : null}
      </p>
    </div>
  )
}
