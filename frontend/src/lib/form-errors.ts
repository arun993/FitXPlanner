import type { FieldValues, Path, UseFormSetError } from 'react-hook-form'

import { ApiError } from '@/services/api'

const FALLBACK_MESSAGE = 'Something went wrong. Please try again.'

/**
 * Shows API validation messages next to the matching form fields.
 * Returns the message for a form-level alert, or null when every problem was shown on a field.
 */
export function applyApiErrors<T extends FieldValues>(
  error: unknown,
  setError: UseFormSetError<T>,
  fields: readonly Path<T>[],
): string | null {
  if (!(error instanceof ApiError)) return FALLBACK_MESSAGE

  const fieldErrors = error.fieldErrors
  let shown = 0
  for (const field of fields) {
    const message = fieldErrors[field]
    if (message) {
      setError(field, { type: 'server', message })
      shown += 1
    }
  }
  return shown > 0 ? null : error.message
}
