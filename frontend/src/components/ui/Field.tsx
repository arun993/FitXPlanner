import type { ReactNode } from 'react'

import type { FieldMessageProps } from '@/components/ui/field-utils'
import { cn } from '@/lib/cn'

interface FieldProps extends FieldMessageProps {
  id: string
  label: ReactNode
  required?: boolean
  className?: string
  children: ReactNode
}

/** Label, control and hint/error text, wired together for screen readers. */
export function Field({ id, label, hint, error, required, className, children }: FieldProps) {
  return (
    <div className={cn('space-y-1.5', className)}>
      <label htmlFor={id} className="block text-sm font-medium text-foreground">
        {label}
        {required && (
          <span className="text-red-600 dark:text-red-400" aria-hidden>
            {' '}
            *
          </span>
        )}
      </label>
      {children}
      {error ? (
        <p id={`${id}-error`} className="text-sm text-red-600 dark:text-red-400">
          {error}
        </p>
      ) : (
        hint && (
          <p id={`${id}-hint`} className="text-xs text-muted">
            {hint}
          </p>
        )
      )}
    </div>
  )
}
