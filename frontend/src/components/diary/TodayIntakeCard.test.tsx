import { screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { todayLocal } from '@/lib/dates'
import { SAMPLE_ANALYSIS } from '@/test/fixtures/body-analysis'
import { dayOf, entryOf } from '@/test/fixtures/diary'
import { COOKED_RICE } from '@/test/fixtures/foods'
import type { RecordedRequest } from '@/test/mock-api'
import { signedInAs } from '@/test/session'
import { renderApp, TEST_PROFILE, TEST_USER } from '@/test/utils'
import type { ProgressSummary } from '@/types/api'

const SUMMARY: ProgressSummary = {
  goal: {
    direction: 'gain',
    start_date: '2026-11-01',
    start_weight_kg: 52,
    current_date: '2026-12-20',
    current_weight_kg: 53,
    target_weight_kg: 56,
    change_kg: 1,
    remaining_kg: 3,
    completion_pct: 25,
    reached: false,
  },
  target_kcal: 2000,
  weeks: [],
  months: [],
}

describe('dashboard: today and the weight goal', () => {
  it("shows today's intake from the diary and the goal from the check-ins", async () => {
    const { requests } = signedInAs(TEST_USER, {
      'GET /api/v1/profile': { status: 200, body: TEST_PROFILE },
      'GET /api/v1/calculator/body-analysis': { status: 200, body: SAMPLE_ANALYSIS },
      'GET /api/v1/diary': {
        status: 200,
        body: dayOf(todayLocal(), [entryOf(COOKED_RICE, 400, 'lunch', todayLocal())]),
      },
      'GET /api/v1/progress/summary': { status: 200, body: SUMMARY },
    })
    renderApp('/dashboard')

    const calories = await screen.findByRole('progressbar', { name: 'Calories' })
    expect(calories).toHaveAttribute('aria-valuetext', '500 of 2,000 kcal · 1,500 kcal left')
    expect(screen.getByText('1 food logged.')).toBeInTheDocument()
    const goal = within(
      (await screen.findByRole('heading', { name: 'Weight goal' })).closest(
        '.rounded-card',
      ) as HTMLElement,
    )
    expect(goal.getByRole('progressbar', { name: 'Goal completion' })).toHaveAttribute(
      'aria-valuenow',
      '25',
    )
    expect(goal.getByText('3 kg to gain to reach 56 kg.')).toBeInTheDocument()
    const diaryCall = requests.find((r: RecordedRequest) => r.path === '/api/v1/diary')
    expect(diaryCall?.search).toBe(`?date=${todayLocal()}`)
  })
})
