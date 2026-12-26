import { screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { SAMPLE_ANALYSIS } from '@/test/fixtures/body-analysis'
import { samplePlan } from '@/test/fixtures/diet'
import { errorBody, type RecordedRequest } from '@/test/mock-api'
import { signedInAs } from '@/test/session'
import { renderApp, TEST_PROFILE, TEST_USER } from '@/test/utils'

const BASE = {
  'GET /api/v1/profile': { status: 200, body: TEST_PROFILE },
  'GET /api/v1/calculator/body-analysis': { status: 200, body: SAMPLE_ANALYSIS },
}

describe("dashboard: today's meals", () => {
  it('shows the saved plan the user follows, meal by meal', async () => {
    const plan = samplePlan({ status: 'saved', is_active: true, name: 'Weekday plan' })
    const { requests } = signedInAs(TEST_USER, {
      ...BASE,
      'GET /api/v1/diet/current': { status: 200, body: plan },
    })
    renderApp('/dashboard')

    const meals = within(await screen.findByRole('list', { name: 'Today’s meals' }))
    expect(meals.getByText('Breakfast')).toBeInTheDocument()
    expect(meals.getByText('· Roti, toor dal and ghee')).toBeInTheDocument()
    expect(screen.getByText('Weekday plan')).toBeInTheDocument()
    expect(screen.getByText(/estimated ₹47 of your ₹150 budget/)).toBeInTheDocument()
    const call = requests.find((r: RecordedRequest) => r.path === '/api/v1/diet/current')
    expect(call?.search).toBe('?saved=true') // plans still being tried are left out
  })

  it('points to the Diet Planner when there is no saved plan', async () => {
    signedInAs(TEST_USER, {
      ...BASE,
      'GET /api/v1/diet/current': {
        status: 404,
        body: errorBody('not_found', 'You have no diet plan yet.'),
      },
    })
    renderApp('/dashboard')

    expect(await screen.findByText(/No saved diet plan yet/)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /Make a plan/ })).toHaveAttribute('href', '/diet')
  })
})
