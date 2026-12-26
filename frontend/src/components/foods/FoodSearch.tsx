import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { Search, TriangleAlert } from 'lucide-react'
import { useId, useState, type KeyboardEvent, type ReactNode } from 'react'

import { Badge } from '@/components/ui/Badge'
import { Field } from '@/components/ui/Field'
import { controlClasses, fieldMessageId } from '@/components/ui/field-utils'
import { useDebouncedValue } from '@/hooks/useDebouncedValue'
import { cn } from '@/lib/cn'
import { ALLERGEN_LABELS } from '@/lib/foods'
import { formatNumber } from '@/lib/format'
import { FOODS_QUERY_KEY } from '@/lib/queryKeys'
import { searchFoods } from '@/services/foods'
import type { Allergen, FoodSummary } from '@/types/api'

interface FoodSearchProps {
  label: string
  hint?: ReactNode
  placeholder?: string
  onSelect: (food: FoodSummary) => void
  /** Foods that cannot be chosen again (already in the list). */
  excludeIds?: readonly number[]
  /** Shown under "No foods match", e.g. a link to add your own food. */
  noMatches?: ReactNode
  /** The user's allergies: results containing one are marked. */
  warnAllergens?: readonly Allergen[]
  /** How many results to show. */
  limit?: number
  error?: string
}

/**
 * Search-as-you-type food picker (ARIA combobox with a listbox). Arrow keys move through the
 * results, Enter picks one and Escape closes the list. With an empty box it suggests
 * everyday foods. Hindi and regional names match too (the API searches aliases).
 */
export function FoodSearch({
  label,
  hint,
  placeholder = 'Search foods, e.g. dal, paneer or banana',
  onSelect,
  excludeIds = [],
  noMatches,
  warnAllergens = [],
  limit = 8,
  error,
}: FoodSearchProps) {
  const inputId = useId()
  const listId = useId()
  const [text, setText] = useState('')
  const [open, setOpen] = useState(false)
  const [active, setActive] = useState(0)
  const query = useDebouncedValue(text.trim(), 250)

  const results = useQuery({
    queryKey: [...FOODS_QUERY_KEY, 'search', { q: query, limit }],
    queryFn: ({ signal }) => searchFoods({ q: query || undefined, limit }, signal),
    enabled: open,
    placeholderData: keepPreviousData,
    staleTime: 60_000,
  })
  const options = (results.data?.items ?? []).filter((food) => !excludeIds.includes(food.id))
  const settled = query === text.trim() && !results.isPlaceholderData && !results.isFetching
  const activeIndex = Math.min(active, Math.max(options.length - 1, 0))
  const optionId = (index: number) => `${listId}-option-${index}`

  function choose(food: FoodSummary) {
    onSelect(food)
    setText('')
    setActive(0)
    setOpen(false)
  }

  function onKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === 'ArrowDown') {
      event.preventDefault()
      if (!open) setOpen(true)
      else setActive(Math.min(activeIndex + 1, options.length - 1))
    } else if (event.key === 'ArrowUp') {
      event.preventDefault()
      setActive(Math.max(activeIndex - 1, 0))
    } else if (event.key === 'Enter') {
      // Never submit the surrounding form from the search box.
      event.preventDefault()
      const food = options[activeIndex]
      if (open && food) choose(food)
    } else if (event.key === 'Escape' && open) {
      event.preventDefault()
      event.stopPropagation()
      setOpen(false)
    }
  }

  const showList = open && (results.data !== undefined || results.isError)
  let status = ''
  if (showList && settled) {
    status = results.isError
      ? 'Foods could not be loaded.'
      : options.length === 0
        ? 'No foods match.'
        : `${options.length} foods shown${results.data && results.data.total > limit ? ` of ${results.data.total}` : ''}.`
  }

  return (
    <Field id={inputId} label={label} hint={hint} error={error}>
      <div className="relative">
        <Search
          className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted"
          aria-hidden
        />
        <input
          id={inputId}
          type="search"
          role="combobox"
          autoComplete="off"
          spellCheck={false}
          aria-autocomplete="list"
          aria-expanded={showList}
          aria-controls={listId}
          aria-activedescendant={showList && options.length > 0 ? optionId(activeIndex) : undefined}
          aria-invalid={error ? true : undefined}
          aria-describedby={fieldMessageId(inputId, { hint, error })}
          placeholder={placeholder}
          value={text}
          className={cn(controlClasses, 'pl-9')}
          onChange={(event) => {
            setText(event.target.value)
            setActive(0)
            setOpen(true)
          }}
          onFocus={() => setOpen(true)}
          onBlur={() => setOpen(false)}
          onKeyDown={onKeyDown}
        />
        {showList && (
          <div
            // Keep focus in the input while the pointer picks an option.
            onMouseDown={(event) => event.preventDefault()}
            className="absolute inset-x-0 top-full z-30 mt-1 max-h-80 overflow-y-auto rounded-lg border border-border bg-surface py-1 shadow-elevated"
          >
            {!text.trim() && options.length > 0 && (
              <p className="px-3 pt-1.5 pb-1 text-xs font-medium text-muted">Everyday foods</p>
            )}
            <ul id={listId} role="listbox" aria-label={`${label}: results`}>
              {options.map((food, index) => (
                <li
                  key={food.id}
                  id={optionId(index)}
                  role="option"
                  aria-selected={index === activeIndex}
                  onClick={() => choose(food)}
                  onMouseMove={() => setActive(index)}
                  className={cn(
                    'cursor-pointer px-3 py-2',
                    index === activeIndex && 'bg-brand-50 dark:bg-brand-950',
                  )}
                >
                  <span className="flex items-center gap-2">
                    <span className="truncate text-sm font-medium">{food.name}</span>
                    {food.is_own && <Badge tone="brand">Yours</Badge>}
                    {food.allergens
                      .filter((allergen) => warnAllergens.includes(allergen))
                      .map((allergen) => (
                        <Badge key={allergen} tone="danger" icon={TriangleAlert}>
                          {ALLERGEN_LABELS[allergen]}
                        </Badge>
                      ))}
                  </span>
                  <span className="block text-xs text-muted">
                    {food.category.name} · {formatNumber(food.per_100g.kcal, 0)} kcal ·{' '}
                    {formatNumber(food.per_100g.protein_g)} g protein per 100 g
                  </span>
                </li>
              ))}
            </ul>
            {settled && options.length === 0 && (
              <div className="px-3 py-2 text-sm text-muted">
                {results.isError ? (
                  'Foods could not be loaded. Try again.'
                ) : (
                  <>
                    <p>No foods match “{text.trim()}”.</p>
                    {noMatches}
                  </>
                )}
              </div>
            )}
            {settled && results.data && results.data.total > limit && (
              <p className="border-t border-border px-3 pt-2 pb-1 text-xs text-muted">
                Showing {limit} of {formatNumber(results.data.total, 0)}. Type more to narrow the
                list.
              </p>
            )}
          </div>
        )}
        <span className="sr-only" role="status">
          {status}
        </span>
      </div>
    </Field>
  )
}
