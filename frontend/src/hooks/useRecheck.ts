import { useEffect } from 'react'
import type { FieldValues, Path, UseFormReturn } from 'react-hook-form'

/**
 * Re-validates `fields` whenever `watched` changes, if the user has typed in them or they
 * show an error. Errors that depend on other boxes ("calories do not match the
 * macronutrients") then appear and clear as those boxes change, while untouched fields
 * stay quiet.
 */
export function useRecheck<T extends FieldValues>(
  form: Pick<UseFormReturn<T>, 'getFieldState' | 'trigger'>,
  fields: readonly Path<T>[],
  watched: unknown,
): void {
  const { getFieldState, trigger } = form
  const fieldsKey = fields.join('|')
  const watchedKey = JSON.stringify(watched)
  useEffect(() => {
    const due = (fieldsKey.split('|') as Path<T>[]).filter((field) => {
      const state = getFieldState(field)
      return state.error !== undefined || state.isDirty
    })
    if (due.length > 0) void trigger(due)
  }, [fieldsKey, watchedKey, getFieldState, trigger])
}
