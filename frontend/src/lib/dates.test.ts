import { describe, expect, it } from 'vitest'

import { addDays, dayName, daysBetween, isLocalDate, toLocalDate } from '@/lib/dates'

describe('local dates', () => {
  it('uses the local calendar day, not the UTC one', () => {
    // 11:30 pm on 24 December, local time: still the 24th whatever UTC says.
    expect(toLocalDate(new Date(2026, 11, 24, 23, 30))).toBe('2026-12-24')
    expect(toLocalDate(new Date(2027, 0, 1, 0, 5))).toBe('2027-01-01')
  })

  it('adds days across months, years and leap days', () => {
    expect(addDays('2026-12-31', 1)).toBe('2027-01-01')
    expect(addDays('2028-03-01', -1)).toBe('2028-02-29')
    expect(addDays('2026-12-25', -6)).toBe('2026-12-19')
    expect(daysBetween('2026-12-19', '2026-12-25')).toBe(6)
    expect(daysBetween('2026-12-25', '2026-12-24')).toBe(-1)
  })

  it('accepts only real calendar dates', () => {
    expect(isLocalDate('2026-12-25')).toBe(true)
    expect(isLocalDate('2026-02-30')).toBe(false)
    expect(isLocalDate('25-12-2026')).toBe(false)
    expect(isLocalDate('')).toBe(false)
    expect(isLocalDate(null)).toBe(false)
  })

  it('names nearby days', () => {
    expect(dayName('2026-12-25', '2026-12-25')).toBe('Today')
    expect(dayName('2026-12-24', '2026-12-25')).toBe('Yesterday')
    expect(dayName('2026-12-21', '2026-12-25')).toBe('Monday, 21 December')
  })
})
