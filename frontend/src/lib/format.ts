/** Formatting helpers. Indian English conventions: "25 December", "₹1,250". */

const longDate = new Intl.DateTimeFormat('en-IN', {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
})

const fullDate = new Intl.DateTimeFormat('en-IN', {
  day: 'numeric',
  month: 'long',
  year: 'numeric',
})
const rupees = new Intl.NumberFormat('en-IN', {
  style: 'currency',
  currency: 'INR',
  maximumFractionDigits: 0,
})
const decimal = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 1 })

export function formatLongDate(date: Date): string {
  return longDate.format(date)
}

/** "24 January 2027" */
export function formatDate(value: Date | string): string {
  return fullDate.format(typeof value === 'string' ? new Date(value) : value)
}

/** "₹1,250" (whole rupees: prices are estimates) */
export function formatRupees(amount: number): string {
  return rupees.format(amount)
}

/** "61.5", "1,250" */
export function formatNumber(value: number): string {
  return decimal.format(value)
}

/** "Asha Rao" -> "AR"; "asha" -> "A". */
export function initials(fullName: string): string {
  const letters = fullName
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part.charAt(0).toUpperCase())
    .join('')
  return letters || '?'
}

export function firstName(fullName: string): string {
  return fullName.trim().split(/\s+/)[0] ?? ''
}

/** Greeting for the local time of day. */
export function greeting(date: Date): string {
  const hour = date.getHours()
  if (hour < 12) return 'Good morning'
  if (hour < 17) return 'Good afternoon'
  return 'Good evening'
}
