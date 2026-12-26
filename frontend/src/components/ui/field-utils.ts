import type { ReactNode } from 'react'

import { cn } from '@/lib/cn'

export interface FieldMessageProps {
  /** Short help text below the control (hidden while an error is shown). */
  hint?: ReactNode
  /** Validation message; also marks the control as invalid. */
  error?: string
}

/** The id a control should reference from aria-describedby, if any. */
export function fieldMessageId(id: string, { hint, error }: FieldMessageProps): string | undefined {
  if (error) return `${id}-error`
  if (hint) return `${id}-hint`
  return undefined
}

/** Shared look of text inputs and selects. */
export const controlClasses = cn(
  'block h-10 w-full rounded-lg border border-border bg-surface px-3 text-sm text-foreground shadow-sm',
  'placeholder:text-muted/70 transition-colors',
  'focus-visible:border-brand-600 focus-visible:outline-2 focus-visible:-outline-offset-1 focus-visible:outline-ring',
  'disabled:cursor-not-allowed disabled:bg-surface-muted disabled:opacity-70',
  'aria-invalid:border-red-500 aria-invalid:focus-visible:outline-red-500',
)
