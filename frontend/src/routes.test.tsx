import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import { fakeAuth, renderApp, TEST_USER } from '@/test/utils'

const pageHeading = (name: string | RegExp) => screen.findByRole('heading', { level: 1, name })

describe('route guards', () => {
  it('sends anonymous visitors to sign-in and remembers the page they wanted', async () => {
    const { router } = renderApp('/diet', { auth: fakeAuth({ status: 'anonymous', user: null }) })

    expect(await pageHeading('Welcome back')).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/login')
    expect(router.state.location.search).toBe('?next=%2Fdiet')
  })

  it('sends signed-in users without a profile to onboarding', async () => {
    const { router } = renderApp('/dashboard', {
      auth: fakeAuth({ user: { ...TEST_USER, has_profile: false } }),
    })

    expect(await pageHeading('Set up your profile')).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/onboarding')
  })

  it('keeps users who have a profile out of onboarding', async () => {
    const { router } = renderApp('/onboarding', { auth: fakeAuth() })

    expect(await pageHeading(/Asha$/)).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/dashboard')
  })

  it('sends signed-in users from sign-in to the page in ?next=', async () => {
    const { router } = renderApp('/login?next=%2Fdiary', { auth: fakeAuth() })

    expect(await pageHeading('Food Diary')).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/diary')
  })

  it('ignores a ?next= that points to another site', async () => {
    const { router } = renderApp('/login?next=%2F%2Fevil.example', { auth: fakeAuth() })

    expect(await pageHeading(/Asha$/)).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/dashboard')
  })

  it('shows a loading screen while the account is checked', () => {
    renderApp('/dashboard', { auth: fakeAuth({ status: 'loading', user: null }) })

    expect(screen.getByRole('status')).toHaveTextContent(/Loading/)
  })

  it('offers a retry when the account cannot be loaded', async () => {
    const retry = vi.fn()
    const { user } = renderApp('/dashboard', {
      auth: fakeAuth({
        status: 'error',
        user: null,
        error: new Error('Cannot reach the FitPlanner server.'),
        retry,
      }),
    })

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Cannot reach the FitPlanner server.',
    )
    await user.click(screen.getByRole('button', { name: 'Try again' }))
    expect(retry).toHaveBeenCalledTimes(1)
  })

  it('opens the dashboard at /', async () => {
    const { router } = renderApp('/', { auth: fakeAuth() })

    expect(await pageHeading(/Asha$/)).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/dashboard')
  })

  it('shows the not-found page for unknown paths', async () => {
    renderApp('/no-such-page', { auth: fakeAuth() })

    expect(await pageHeading('Page not found')).toBeInTheDocument()
  })

  it('keeps the system status page public', async () => {
    renderApp('/status', { auth: fakeAuth({ status: 'anonymous', user: null }) })

    expect(await screen.findByRole('heading', { name: 'System status' })).toBeInTheDocument()
  })
})

describe('sections', () => {
  it.each([
    ['/profile', 'My Profile'],
    ['/diet', 'Diet Planner'],
    ['/calculator', 'Calorie Calculator'],
    ['/diary', 'Food Diary'],
    ['/workouts', 'Workout Planner'],
    ['/progress', 'Progress Tracker'],
    ['/grocery', 'Grocery Planner'],
    ['/assistant', 'AI Fitness Assistant'],
    ['/settings', 'Settings'],
  ])('%s renders the %s page', async (path, title) => {
    renderApp(path, { auth: fakeAuth() })

    expect(await pageHeading(title)).toBeInTheDocument()
    // The title is set in an effect, which can run just after the heading appears.
    await waitFor(() => expect(document.title).toBe(`${title} · FitPlanner`))
  })

  it('shows what a planned section will do and when', async () => {
    renderApp('/assistant', { auth: fakeAuth() })
    await pageHeading('AI Fitness Assistant')

    const main = within(screen.getByRole('main'))
    expect(main.getByText('Arrives in Phase 10')).toBeInTheDocument()
    expect(main.getByText(/high-protein breakfast/)).toBeInTheDocument()
  })
})
