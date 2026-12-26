import type { LocalDate } from '@/types/api'

/**
 * Calendar dates in the user's own time zone, as "YYYY-MM-DD" strings. The diary and the
 * progress tracker send these to the API (ARCHITECTURE §8), so a late dinner in India is
 * never moved to the next day by the server's UTC clock. Strings never go through UTC.
 */

const ISO_DATE = /^(\d{4})-(\d{2})-(\d{2})$/

const pad = (value: number) => String(value).padStart(2, '0')

export function toLocalDate(date: Date): LocalDate {
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

export function todayLocal(now: Date = new Date()): LocalDate {
  return toLocalDate(now)
}

/** Midday on that date, so adding days never trips over a daylight-saving change. */
export function fromLocalDate(value: LocalDate): Date {
  const [, year, month, day] = ISO_DATE.exec(value) ?? []
  return new Date(Number(year), Number(month) - 1, Number(day), 12)
}

export function isLocalDate(value: string | null | undefined): value is LocalDate {
  const match = value ? ISO_DATE.exec(value) : null
  if (!match || !value) return false
  return toLocalDate(fromLocalDate(value)) === value
}

export function addDays(value: LocalDate, days: number): LocalDate {
  const date = fromLocalDate(value)
  date.setDate(date.getDate() + days)
  return toLocalDate(date)
}

/** Whole days from `from` to `to` (negative when `to` is earlier). */
export function daysBetween(from: LocalDate, to: LocalDate): number {
  return Math.round((fromLocalDate(to).getTime() - fromLocalDate(from).getTime()) / 86_400_000)
}

const weekdayDayMonth = new Intl.DateTimeFormat('en-IN', {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
})
const dayMonth = new Intl.DateTimeFormat('en-IN', { day: 'numeric', month: 'short' })
const dayMonthYear = new Intl.DateTimeFormat('en-IN', {
  day: 'numeric',
  month: 'short',
  year: 'numeric',
})
const shortWeekday = new Intl.DateTimeFormat('en-IN', { weekday: 'short' })
const monthYear = new Intl.DateTimeFormat('en-IN', { month: 'long', year: 'numeric' })

/** "Today", "Yesterday", or "Wednesday, 23 December". */
export function dayName(value: LocalDate, today: LocalDate): string {
  const offset = daysBetween(today, value)
  if (offset === 0) return 'Today'
  if (offset === -1) return 'Yesterday'
  if (offset === 1) return 'Tomorrow'
  return weekdayDayMonth.format(fromLocalDate(value))
}

/** "Friday, 25 December" */
export function longDay(value: LocalDate): string {
  return weekdayDayMonth.format(fromLocalDate(value))
}

/** "25 Dec" */
export function shortDay(value: LocalDate): string {
  return dayMonth.format(fromLocalDate(value))
}

/** "25 Dec 2026" */
export function mediumDate(value: LocalDate): string {
  return dayMonthYear.format(fromLocalDate(value))
}

/** "Fri" */
export function weekday(value: LocalDate): string {
  return shortWeekday.format(fromLocalDate(value))
}

/** "December 2026" */
export function monthName(value: LocalDate): string {
  return monthYear.format(fromLocalDate(value))
}
