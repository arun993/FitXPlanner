import { z } from 'zod'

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
