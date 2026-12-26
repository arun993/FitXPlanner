import { useId, type ComponentProps } from 'react'

import { cn } from '@/lib/cn'

export interface Choice {
  value: string
  label: string
  description?: string
}

interface ChoiceCardsProps extends Omit<ComponentProps<'input'>, 'type' | 'value'> {
  legend: string
  choices: Choice[]
  error?: string
  /** Grid columns on wide screens. */
  columns?: 2 | 3
  className?: string
}

/**
 * Single choice shown as cards: native radio buttons, so arrow keys and screen readers work.
 * Each radio is named by its label and described by its description.
 * Spread React Hook Form's register(name) into it; the props go to every radio.
 */
export function ChoiceCards({
  legend,
  choices,
  error,
  columns = 2,
  className,
  ...inputProps
}: ChoiceCardsProps) {
  const baseId = useId()
  const errorId = `${baseId}-error`

  return (
    <fieldset className={cn('space-y-2', className)} aria-describedby={error ? errorId : undefined}>
      <legend className="mb-2 text-sm font-medium text-foreground">{legend}</legend>
      <div className={cn('grid gap-2', columns === 3 ? 'sm:grid-cols-3' : 'sm:grid-cols-2')}>
        {choices.map((choice, index) => {
          const labelId = `${baseId}-${index}-label`
          const descriptionId = choice.description ? `${baseId}-${index}-description` : undefined
          return (
            <label
              key={choice.value}
              className={cn(
                'flex cursor-pointer gap-3 rounded-xl border border-border bg-surface p-3 text-sm shadow-sm transition-colors',
                'hover:bg-surface-muted has-checked:border-brand-600 has-checked:bg-brand-50',
                'dark:has-checked:border-brand-400 dark:has-checked:bg-brand-950/60',
                'has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-ring',
                error && 'border-red-500',
              )}
            >
              <input
                type="radio"
                value={choice.value}
                aria-labelledby={labelId}
                aria-describedby={descriptionId}
                aria-invalid={error ? true : undefined}
                className="mt-0.5 size-4 shrink-0 accent-brand-700 focus-visible:outline-none dark:accent-brand-400"
                {...inputProps}
              />
              <span className="min-w-0">
                <span id={labelId} className="block font-medium">
                  {choice.label}
                </span>
                {choice.description && (
                  <span id={descriptionId} className="mt-0.5 block text-xs text-muted">
                    {choice.description}
                  </span>
                )}
              </span>
            </label>
          )
        })}
      </div>
      {error && (
        <p id={errorId} className="text-sm text-red-600 dark:text-red-400">
          {error}
        </p>
      )}
    </fieldset>
  )
}
