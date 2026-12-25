import { act, screen, within } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import { session } from '@/lib/session'
import { errorBody, mockApi } from '@/test/mock-api'
import { renderApp, TEST_USER } from '@/test/utils'

const HEALTH_OK = {
  status: 'ok',
  app: 'FitPlanner',
  version: '0.1.0',
  environment: 'test',
  database: 'ok',
  ai_assistant: 'not_configured',
}

describe('AuthProvider', () => {
  // Regression: clearing the cache on a first, anonymous visit detached in-flight queries.
  it('leaves public pages loading their data for anonymous visitors', async () => {
    mockApi({ 'GET /api/v1/health': { status: 200, body: HEALTH_OK } })

    renderApp('/status')

    expect(await screen.findByText('Connected')).toBeInTheDocument()
    expect(screen.getByText('Online')).toBeInTheDocument()
  })

  it('keeps a public page working when the session ends while it is open', async () => {
    const requests = mockApi({
      'GET /api/v1/auth/me': { status: 200, body: TEST_USER },
      'GET /api/v1/health': { status: 200, body: HEALTH_OK },
    })
    session.start('saved-token')
    renderApp('/status')
    expect(await screen.findByText('Connected')).toBeInTheDocument()

    act(() => session.end('signed_out'))

    expect(await screen.findByText('Connected')).toBeInTheDocument()
    const healthChecks = requests.filter((request) => request.path === '/api/v1/health')
    expect(healthChecks.length).toBeGreaterThanOrEqual(2)
    expect(healthChecks.at(-1)?.headers.get('Authorization')).toBeNull()
  })

  it('restores a saved session', async () => {
    const requests = mockApi({ 'GET /api/v1/auth/me': { status: 200, body: TEST_USER } })
    session.start('saved-token')

    renderApp('/dashboard')

    expect(await screen.findByRole('heading', { level: 1, name: /Asha$/ })).toBeInTheDocument()
    expect(requests[0].headers.get('Authorization')).toBe('Bearer saved-token')
  })

  it('ends the session when the API rejects the saved token', async () => {
    mockApi({
      'GET /api/v1/auth/me': { status: 401, body: errorBody('not_authenticated', 'Token expired') },
    })
    session.start('expired-token')

    const { router } = renderApp('/diary')

    expect(
      await screen.findByRole('heading', { level: 1, name: 'Welcome back' }),
    ).toBeInTheDocument()
    expect(router.state.location.search).toBe('?next=%2Fdiary')
    expect(session.getToken()).toBeNull()
    expect(localStorage.getItem('fitplanner.session')).toBeNull()
    expect(await screen.findByText('Your session has ended')).toBeInTheDocument()
  })

  it('offers a retry when the server cannot be reached', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))
    session.start('saved-token')

    renderApp('/dashboard')

    expect(await screen.findByRole('alert')).toHaveTextContent('Cannot reach the FitPlanner server')
    expect(screen.getByRole('button', { name: 'Try again' })).toBeInTheDocument()
    expect(session.getToken()).toBe('saved-token') // a network problem is not a sign-out
  })

  it('signs out, forgets the token and returns to sign-in', async () => {
    mockApi({ 'GET /api/v1/auth/me': { status: 200, body: TEST_USER } })
    session.start('saved-token')
    const { user, router, queryClient } = renderApp('/settings')
    await screen.findByRole('heading', { level: 1, name: 'Settings' })

    await user.click(within(screen.getByRole('main')).getByRole('button', { name: 'Sign out' }))

    expect(
      await screen.findByRole('heading', { level: 1, name: 'Welcome back' }),
    ).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/login')
    expect(session.getToken()).toBeNull()
    expect(queryClient.getQueryData(['auth', 'me'])).toBeUndefined()
    expect(screen.queryByText('Your session has ended')).not.toBeInTheDocument()
  })
})
