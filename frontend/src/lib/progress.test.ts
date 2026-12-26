import { describe, expect, it } from 'vitest'

import { addDays, todayLocal } from '@/lib/dates'
import {
  checkInSchema,
  compareRecords,
  formatDelta,
  goalSentence,
  inRange,
  newCheckIn,
} from '@/lib/progress'
import type { GoalProgress, ProgressRecord } from '@/types/api'

const record = (id: number, date: string, weight: number, extra: Partial<ProgressRecord> = {}) =>
  ({
    id,
    recorded_on: date,
    weight_kg: weight,
    waist_cm: null,
    chest_cm: null,
    arm_cm: null,
    hip_cm: null,
    body_fat_pct: null,
    notes: null,
    created_at: '',
    updated_at: '',
    ...extra,
  }) satisfies ProgressRecord

const goal = (changes: Partial<GoalProgress>): GoalProgress => ({
  direction: 'lose',
  start_date: '2026-11-01',
  start_weight_kg: 82,
  current_date: '2026-12-20',
  current_weight_kg: 79,
  target_weight_kg: 76,
  change_kg: -3,
  remaining_kg: -3,
  completion_pct: 50,
  reached: false,
  ...changes,
})

describe('the check-in form', () => {
  it('turns empty measurements into null and numbers into numbers', () => {
    const parsed = checkInSchema.parse({ ...newCheckIn(61.5), waist_cm: ' 80 ', notes: ' ok ' })
    expect(parsed).toMatchObject({ weight_kg: 61.5, waist_cm: 80, chest_cm: null, notes: 'ok' })
  })

  it('refuses a future date and values out of range', () => {
    const result = checkInSchema.safeParse({
      ...newCheckIn(20),
      recorded_on: addDays(todayLocal(), 1),
      body_fat_pct: '80',
    })
    expect(result.success).toBe(false)
    const messages = result.error?.issues.map(
      (issue) => `${String(issue.path[0])}: ${issue.message}`,
    )
    expect(messages).toEqual([
      'recorded_on: The date cannot be in the future',
      'weight_kg: Enter 25 to 300 kg',
      'body_fat_pct: Enter 3 to 70 %, or leave it empty',
    ])
  })
})

describe('progress helpers', () => {
  it('formats changes with a sign', () => {
    expect(formatDelta(-0.44, 'kg')).toBe('−0.4 kg')
    expect(formatDelta(1.25, 'cm')).toBe('+1.3 cm')
    expect(formatDelta(0.02, 'kg')).toBe('no change')
  })

  it('describes the goal', () => {
    expect(goalSentence(goal({}))).toBe('3 kg to lose to reach 76 kg.')
    expect(goalSentence(goal({ current_weight_kg: 83, change_kg: 1, remaining_kg: -7 }))).toBe(
      '7 kg to lose to reach 76 kg. Your weight has moved 1 kg the other way since your first check-in.',
    )
    expect(goalSentence(goal({ reached: true, remaining_kg: 0 }))).toBe(
      'You have reached your 76 kg target.',
    )
    expect(
      goalSentence(goal({ direction: 'maintain', completion_pct: null, remaining_kg: -1.5 })),
    ).toBe('You are 1.5 kg above your 76 kg target.')
  })

  it('compares two check-ins measurement by measurement', () => {
    const rows = compareRecords(
      record(1, '2026-11-01', 82, { waist_cm: 94 }),
      record(2, '2026-12-01', 80.5, { waist_cm: 91, hip_cm: 99 }),
    )
    const byKey = Object.fromEntries(rows.map((row) => [row.metric.key, row.change]))
    expect(byKey.weight_kg).toBeCloseTo(-1.5)
    expect(byKey.waist_cm).toBe(-3)
    expect(byKey.hip_cm).toBeNull() // only measured once
  })

  it('limits the chart to a period', () => {
    const records = [record(1, '2026-01-01', 82), record(2, '2026-12-01', 80)]
    expect(inRange(records, '30', '2026-12-25').map((r) => r.id)).toEqual([2])
    expect(inRange(records, 'all', '2026-12-25')).toHaveLength(2)
  })
})
