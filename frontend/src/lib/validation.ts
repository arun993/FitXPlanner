import { z } from '@/lib/zod'

// Client-side checks for instant feedback. The API validates everything again.

export const emailSchema = z
  .string()
  .trim()
  .min(1, 'Enter your email address')
  .max(255, 'Use at most 255 characters')
  .pipe(z.email('Enter a valid email address'))

export const fullNameSchema = z
  .string()
  .trim()
  .min(2, 'Enter your name (at least 2 characters)')
  .max(100, 'Use at most 100 characters')

/** New passwords: length is what matters most (NIST SP 800-63B), so no composition rules. */
export const newPasswordSchema = z
  .string()
  .min(8, 'Use at least 8 characters')
  .max(128, 'Use at most 128 characters')

/** A number typed into a text box: required, within [min, max], optionally whole. */
export function requiredNumber(
  empty: string,
  min: number,
  max: number,
  range: string,
  integer = false,
) {
  return z
    .string()
    .trim()
    .min(1, empty)
    .refine((raw) => {
      const value = Number(raw)
      return (
        Number.isFinite(value) &&
        value >= min &&
        value <= max &&
        (!integer || Number.isInteger(value))
      )
    }, range)
    .transform(Number)
}

/** Like requiredNumber, but an empty box gives null. */
export function optionalNumber(min: number, max: number, range: string) {
  return z
    .string()
    .trim()
    .refine((raw) => raw === '' || (Number(raw) >= min && Number(raw) <= max), range)
    .transform((raw) => (raw === '' ? null : Number(raw)))
}

type IssueAt = (path: string, message: string) => void
type Failed = (...paths: string[]) => boolean

/**
 * A cross-field rule for `z.object(...).check()`. Zod 4 runs object checks even when a
 * field already failed (an empty box then reads as 0), so `failed(...)` lets a rule skip
 * when one of its inputs is invalid: no "target must be below 0 kg" next to an empty box.
 */
export function crossFieldCheck<T>(rule: (values: T, issue: IssueAt, failed: Failed) => void) {
  return (payload: z.core.ParsePayload<T>) => {
    const failedPaths = new Set(payload.issues.map((issue) => String(issue.path?.[0])))
    rule(
      payload.value,
      (path, message) =>
        payload.issues.push({ code: 'custom', path: [path], message, input: payload.value }),
      (...paths) => paths.some((path) => failedPaths.has(path)),
    )
  }
}
