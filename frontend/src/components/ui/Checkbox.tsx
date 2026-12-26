import { useId, type ComponentProps, type ReactNode } from 'react'

import { cn } from '@/lib/cn'

interface CheckboxProps extends Omit<ComponentProps<'input'>, 'type'> {
  label: ReactNode
  description?: ReactNode
  containerClassName?: string
}

/** Labelled checkbox; spread React Hook Form's register(name) into it. */
export function Checkbox({ label, description, containerClassName, id, ...props }: CheckboxProps) {
  const generatedId = useId()
  const inputId = id ?? generatedId
  const descriptionId = description ? `${inputId}-description` : undefined

  return (
    <div className={cn('flex gap-3', containerClassName)}>
      <input
        id={inputId}
        type="checkbox"
        aria-describedby={descriptionId}
        className="mt-0.5 size-4 shrink-0 rounded accent-brand-700 dark:accent-brand-400"
        {...props}
      />
      <div className="min-w-0 text-sm">
        <label htmlFor={inputId} className="cursor-pointer font-medium">
          {label}
        </label>
        {description && (
          <p id={descriptionId} className="mt-0.5 text-muted">
            {description}
          </p>
        )}
      </div>
    </div>
  )
}
