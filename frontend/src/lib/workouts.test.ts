import { describe, expect, it } from 'vitest'

import {
  generatorDefaults,
  restText,
  setsAndReps,
  splitAllows,
  suggestedDate,
  weekStart,
} from '@/lib/workouts'
import { samplePlan } from '@/test/fixtures/workouts'

describe('workout helpers', () => {
  it('writes sets, reps and rest', () => {
    expect(setsAndReps({ sets: 3, reps_min: 8, reps_max: 12, unit: 'reps' })).toBe('3 × 8–12')
    expect(setsAndReps({ sets: 2, reps_min: 20, reps_max: 30, unit: 'seconds' })).toBe(
      '2 × 20–30 s',
    )
    expect(setsAndReps({ sets: 4, reps_min: 5, reps_max: 5, unit: 'reps' })).toBe('4 × 5')
    expect(restText(90)).toBe('90 s')
    expect(restText(120)).toBe('2 min')
    expect(restText(150)).toBe('2 min 30 s')
  })

  it('finds the Monday of a week and a weekday in it', () => {
    expect(weekStart('2026-12-25')).toBe('2026-12-21') // a Friday
    expect(weekStart('2026-12-21')).toBe('2026-12-21')
    expect(weekStart('2026-12-27')).toBe('2026-12-21') // Sunday ends the week
    expect(weekStart('2027-01-01')).toBe('2026-12-28')
    expect(suggestedDate(4, '2026-12-22')).toBe('2026-12-25')
  })

  it('starts the form from the plan, else from the profile', () => {
    expect(generatorDefaults(samplePlan(), 5)).toEqual({
      split: 'recommended',
      days_per_week: 3,
      session_duration_min: 45,
      equipment: ['dumbbell'],
    })
    expect(generatorDefaults(undefined, 0).days_per_week).toBe(3)
    expect(generatorDefaults(undefined, 7).days_per_week).toBe(6)
  })

  it('knows which splits suit the days', () => {
    expect(splitAllows('push_pull_legs', 4)).toBe(false)
    expect(splitAllows('push_pull_legs', 5)).toBe(true)
    expect(splitAllows('upper_lower', 1)).toBe(false)
    expect(splitAllows('recommended', 6)).toBe(true)
  })
})
