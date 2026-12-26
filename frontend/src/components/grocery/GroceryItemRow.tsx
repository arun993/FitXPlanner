import { Trash2 } from 'lucide-react'
import { useId, useState } from 'react'

import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { controlClasses } from '@/components/ui/field-utils'
import { cn } from '@/lib/cn'
import { formatRupees } from '@/lib/format'
import { quantityError, UNIT_LABELS } from '@/lib/grocery'
import type { GroceryItem, GroceryUnit } from '@/types/api'

interface GroceryItemRowProps {
  item: GroceryItem
  busy: boolean
  onChange: (change: { quantity?: number; unit?: GroceryUnit; is_purchased?: boolean }) => void
  onRemove: () => void
}

/** One thing to buy: bought or not, how much, the estimated cost, and remove. */
export function GroceryItemRow({ item, busy, onChange, onRemove }: GroceryItemRowProps) {
  const id = useId()
  const [quantity, setQuantity] = useState(String(item.quantity))
  // The box flips at once; the list from the server confirms it (or puts it back).
  const [checked, setChecked] = useState(item.is_purchased)
  const [saved, setSaved] = useState(item.is_purchased)
  if (saved !== item.is_purchased) {
    setSaved(item.is_purchased)
    setChecked(item.is_purchased)
  }
  const error = quantityError(quantity)

  function commit() {
    if (error) return
    if (Number(quantity) !== item.quantity) onChange({ quantity: Number(quantity) })
  }

  return (
    <li className="flex flex-wrap items-center gap-x-3 gap-y-2 py-3">
      <input
        id={`${id}-bought`}
        type="checkbox"
        checked={checked}
        onChange={(event) => {
          setChecked(event.target.checked)
          onChange({ is_purchased: event.target.checked })
        }}
        className="size-5 shrink-0 rounded accent-brand-700 dark:accent-brand-400"
        aria-label={`Bought ${item.name}`}
      />
      <label
        htmlFor={`${id}-bought`}
        className={cn(
          'min-w-0 flex-1 basis-40 cursor-pointer',
          checked && 'text-muted line-through',
        )}
      >
        {item.name}
        {item.is_custom && (
          <Badge tone="brand" className="ml-2 no-underline">
            Added by you
          </Badge>
        )}
      </label>
      {/* On phones the controls take a second line, indented under the name. */}
      <div className="flex w-full items-center gap-2 pl-8 sm:w-auto sm:pl-0">
        <label htmlFor={`${id}-quantity`} className="sr-only">
          Quantity of {item.name}
        </label>
        <input
          id={`${id}-quantity`}
          inputMode="decimal"
          value={quantity}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? `${id}-error` : undefined}
          onChange={(event) => setQuantity(event.target.value)}
          onBlur={commit}
          onKeyDown={(event) => {
            if (event.key === 'Enter') {
              event.preventDefault()
              commit()
            }
          }}
          className={cn(controlClasses, 'h-9 w-16 text-right tabular-nums sm:w-20')}
        />
        {item.units.length > 1 ? (
          <select
            aria-label={`Unit of ${item.name}`}
            value={item.unit}
            disabled={busy}
            onChange={(event) => onChange({ unit: event.target.value as GroceryUnit })}
            className={cn(controlClasses, 'h-9 w-20 pr-7 sm:w-24')}
          >
            {item.units.map((unit) => (
              <option key={unit} value={unit}>
                {UNIT_LABELS[unit]}
              </option>
            ))}
          </select>
        ) : (
          <span className="w-20 text-sm text-muted sm:w-24">{UNIT_LABELS[item.unit]}</span>
        )}
        <span className="flex-1 text-right text-sm tabular-nums sm:w-20 sm:flex-none">
          {item.estimated_cost_inr === null ? (
            <span className="text-muted">No price</span>
          ) : (
            formatRupees(item.estimated_cost_inr)
          )}
        </span>
        <Button
          variant="ghost"
          size="icon-sm"
          icon={Trash2}
          aria-label={`Remove ${item.name}`}
          disabled={busy}
          onClick={onRemove}
        />
      </div>
      {error && (
        <p id={`${id}-error`} className="w-full text-right text-sm text-red-600 dark:text-red-400">
          {error}
        </p>
      )}
    </li>
  )
}
