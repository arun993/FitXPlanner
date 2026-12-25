import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { samplePlan, summaryOf } from '@/test/fixtures/diet'
import { errorBody, type RecordedRequest } from '@/test/mock-api'
import { signedInAs } from '@/test/session'
import { renderApp, TEST_PROFILE, TEST_USER } from '@/test/utils'
import type { DietPlanSummary } from '@/types/api'

const PROFILE_ROUTE = { 'GET /api/v1/profile': { status: 200, body: TEST_PROFILE } }

function historyRoute(plans: DietPlanSummary[]) {
  return (request: RecordedRequest) => {
    const params = new URLSearchParams(request.search)
    const limit = Number(params.get('limit') ?? 20)
    const offset = Number(params.get('offset') ?? 0)
    return {
      status: 200,
      body: { items: plans.slice(offset, offset + limit), total: plans.length, limit, offset },
    }
  }
}

describe('previous plans', () => {
  it('lists plans newest first and links each to its page', async () => {
    const draft = summaryOf(samplePlan({ id: 9, name: 'Trying a new plan' }))
    const current = summaryOf(samplePlan({ id: 7, status: 'saved', is_active: true }))
    signedInAs(TEST_USER, {
      ...PROFILE_ROUTE,
      'GET /api/v1/diet/history': historyRoute([draft, current]),
    })
    renderApp('/diet/history')

    const list = within(await screen.findByRole('list', { name: 'Diet plans' }))
    const links = list.getAllByRole('link')
    expect(links[0]).toHaveAttribute('href', '/diet') // the unsaved plan lives there
    expect(links[1]).toHaveAttribute('href', '/diet/plans/7')
    expect(within(links[0]).getByText('Not saved yet')).toBeInTheDocument()
    expect(within(links[1]).getByText('Current plan')).toBeInTheDocument()
    expect(
      within(links[1]).getByText(/1,325 kcal · 52 g protein · estimated ₹47/),
    ).toBeInTheDocument()
  })

  it('loads more plans on request', async () => {
    const plans = Array.from({ length: 25 }, (_, index) =>
      summaryOf(samplePlan({ id: 100 + index, name: `Plan ${index + 1}`, status: 'saved' })),
    )
    signedInAs(TEST_USER, { ...PROFILE_ROUTE, 'GET /api/v1/diet/history': historyRoute(plans) })
    const { user } = renderApp('/diet/history')

    const list = await screen.findByRole('list', { name: 'Diet plans' })
    expect(within(list).getAllByRole('link')).toHaveLength(20)
    await user.click(screen.getByRole('button', { name: 'Show more' }))

    await waitFor(() => expect(within(list).getAllByRole('link')).toHaveLength(25))
    expect(screen.queryByRole('button', { name: 'Show more' })).not.toBeInTheDocument()
  })

  it('says when there are no plans yet', async () => {
    signedInAs(TEST_USER, { ...PROFILE_ROUTE, 'GET /api/v1/diet/history': historyRoute([]) })
    renderApp('/diet/history')

    expect(await screen.findByText('No plans yet')).toBeInTheDocument()
  })
})

describe('a saved plan', () => {
  it('can become the current plan', async () => {
    let saved: RecordedRequest | undefined
    const plan = samplePlan({ status: 'saved', is_active: false })
    signedInAs(TEST_USER, {
      ...PROFILE_ROUTE,
      'GET /api/v1/diet/7': { status: 200, body: plan },
      'PUT /api/v1/diet/7': (request) => {
        saved = request
        return { status: 200, body: { ...plan, is_active: true } }
      },
    })
    const { user } = renderApp('/diet/plans/7')

    expect(await screen.findByText('Saved')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Make this my current plan' }))

    expect(await screen.findByText('Saved as your current plan')).toBeInTheDocument()
    expect(saved?.body).toMatchObject({ status: 'saved', is_active: true })
  })

  it('is deleted after confirmation and the history opens', async () => {
    const plan = samplePlan({ status: 'saved' })
    signedInAs(TEST_USER, {
      ...PROFILE_ROUTE,
      'GET /api/v1/diet/7': { status: 200, body: plan },
      'DELETE /api/v1/diet/7': { status: 204 },
      'GET /api/v1/diet/history': historyRoute([]),
    })
    const { user, router } = renderApp('/diet/plans/7')

    await user.click(await screen.findByRole('button', { name: 'Delete' }))
    await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Delete' }))

    expect(await screen.findByText('Plan deleted')).toBeInTheDocument()
    await waitFor(() => expect(router.state.location.pathname).toBe('/diet/history'))
  })

  it("is not found when it is someone else's", async () => {
    signedInAs(TEST_USER, {
      ...PROFILE_ROUTE,
      'GET /api/v1/diet/99': { status: 404, body: errorBody('not_found', 'Diet plan not found.') },
    })
    renderApp('/diet/plans/99')

    expect(await screen.findByText('This plan could not be opened')).toBeInTheDocument()
    expect(screen.getByText(/Diet plan not found\./)).toBeInTheDocument()
  })
})
