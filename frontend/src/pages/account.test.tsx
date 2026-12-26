import { screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { session } from '@/lib/session'
import { errorBody, mockApi, type RecordedRequest } from '@/test/mock-api'
import { signedInAs } from '@/test/session'
import { renderApp, TEST_GUEST, TEST_PROFILE, TEST_TOKEN, TEST_USER } from '@/test/utils'

const PROFILE_ROUTE = { 'GET /api/v1/profile': { status: 200, body: TEST_PROFILE } }
const mainArea = () => within(screen.getByRole('main'))

/** Waits for the signed-in shell, so `main` is the app's main area, not the loading screen. */
const appReady = (name: RegExp | string) => screen.findByRole('heading', { level: 1, name })

describe('continue as guest', () => {
  it('starts a guest session from the sign-in page', async () => {
    const requests = mockApi({
      'POST /api/v1/auth/guest': { status: 201, body: TEST_TOKEN },
      'GET /api/v1/auth/me': (request) =>
        request.headers.get('Authorization') === `Bearer ${TEST_TOKEN.access_token}`
          ? { status: 200, body: TEST_GUEST }
          : { status: 401, body: errorBody('not_authenticated', 'No') },
      ...PROFILE_ROUTE,
    })
    const { user, router } = renderApp('/login')

    await user.click(await screen.findByRole('button', { name: 'Continue as guest' }))

    expect(await screen.findByRole('heading', { level: 1, name: /Guest$/ })).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/dashboard')
    expect(requests.map((request) => `${request.method} ${request.path}`)).toContain(
      'POST /api/v1/auth/guest',
    )
    expect(session.getToken()).toBe(TEST_TOKEN.access_token)
  })

  it('is offered on the registration page too, and reports limits', async () => {
    mockApi({
      'POST /api/v1/auth/guest': {
        status: 429,
        body: errorBody('rate_limited', 'Too many guest accounts from this network.'),
      },
    })
    const { user } = renderApp('/register')

    await user.click(await screen.findByRole('button', { name: 'Continue as guest' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Too many guest accounts')
    expect(session.getToken()).toBeNull()
  })
})

describe('guest account', () => {
  it('shows the banner with the deletion date, and the sample profile', async () => {
    signedInAs(TEST_GUEST, PROFILE_ROUTE)
    renderApp('/dashboard')
    await appReady(/Guest$/)

    expect(mainArea().getByText(/You are using a guest account/)).toBeInTheDocument()
    expect(mainArea().getByText(/deleted on 24 January 2027/)).toBeInTheDocument()
    expect(await mainArea().findByText('₹150')).toBeInTheDocument()
    expect(mainArea().getByText('Target 56 kg')).toBeInTheDocument()
  })

  it('upgrades to a full account from the banner and keeps the session', async () => {
    let upgrade: RecordedRequest | undefined
    const registered = { ...TEST_USER, full_name: 'Asha Rao' }
    const { tokens } = signedInAs(TEST_GUEST, {
      ...PROFILE_ROUTE,
      'POST /api/v1/auth/upgrade': (request) => {
        upgrade = request
        tokens.set('upgraded-token', registered)
        tokens.delete('session-token') // the guest token stops working
        return { status: 200, body: { ...TEST_TOKEN, access_token: 'upgraded-token' } }
      },
    })
    const { user } = renderApp('/dashboard')
    await appReady(/Guest$/)
    await user.click(mainArea().getByRole('button', { name: 'Create account' }))

    const dialog = within(screen.getByRole('dialog', { name: 'Create your account' }))
    await user.type(await dialog.findByLabelText('Full name'), 'Asha Rao') // the form loads lazily
    await user.type(dialog.getByLabelText('Email'), 'asha@example.com')
    await user.type(dialog.getByLabelText('Password'), 'long enough phrase')
    await user.type(dialog.getByLabelText('Confirm password'), 'long enough phrase')
    await user.click(dialog.getByRole('button', { name: 'Create account and keep my data' }))

    expect(await screen.findByText('Account created')).toBeInTheDocument()
    expect(await screen.findByRole('heading', { level: 1, name: /Asha$/ })).toBeInTheDocument()
    expect(screen.queryByText(/You are using a guest account/)).not.toBeInTheDocument()
    expect(upgrade?.headers.get('Authorization')).toBe('Bearer session-token')
    expect(upgrade?.body).toEqual({
      full_name: 'Asha Rao',
      email: 'asha@example.com',
      password: 'long enough phrase',
    })
    expect(session.getToken()).toBe('upgraded-token')
  })

  it('asks before leaving, then deletes the guest account', async () => {
    const { requests } = signedInAs(TEST_GUEST, {
      ...PROFILE_ROUTE,
      'DELETE /api/v1/auth/guest': { status: 204 },
    })
    const { user, router } = renderApp('/dashboard')
    await appReady(/Guest$/)
    const sidebar = within(screen.getByRole('complementary', { name: 'Sidebar' }))

    await user.click(sidebar.getByRole('button', { name: 'Leave guest account' }))
    const dialog = within(screen.getByRole('dialog', { name: 'Leave the guest account?' }))
    await user.click(dialog.getByRole('button', { name: 'Leave and delete data' }))

    expect(
      await screen.findByRole('heading', { level: 1, name: 'Welcome back' }),
    ).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/login')
    expect(requests.some((request) => request.method === 'DELETE')).toBe(true)
    expect(session.getToken()).toBeNull()
  })

  it('offers to keep the data on the settings page instead of a password form', async () => {
    signedInAs(TEST_GUEST)
    renderApp('/settings')

    expect(await screen.findByRole('heading', { name: 'Keep your data' })).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Password' })).not.toBeInTheDocument()
  })
})

describe('profile page', () => {
  it('loads the profile, saves changes and clears the unsaved state', async () => {
    let saved: RecordedRequest | undefined
    signedInAs(TEST_USER, {
      ...PROFILE_ROUTE,
      'PUT /api/v1/profile': (request) => {
        saved = request
        return { status: 200, body: { ...TEST_PROFILE, ...(request.body as object) } }
      },
    })
    const { user } = renderApp('/profile')
    const budget = await screen.findByLabelText('Daily food budget')
    expect(budget).toHaveValue('150')
    expect(screen.getByRole('radio', { name: 'Vegetarian' })).toBeChecked()
    expect(screen.getByRole('button', { name: 'Save changes' })).toBeDisabled()

    await user.clear(budget)
    await user.type(budget, '180')
    expect(screen.getByText('You have unsaved changes.')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Save changes' }))

    expect(await screen.findByText('Profile saved')).toBeInTheDocument()
    expect(saved?.body).toMatchObject({ daily_budget_inr: 180, diet_preference: 'vegetarian' })
    expect(screen.getByText('All changes saved.')).toBeInTheDocument()
  })

  it('shows an error with a retry when the profile cannot be loaded', async () => {
    signedInAs(TEST_USER, {
      'GET /api/v1/profile': { status: 500, body: errorBody('internal_error', 'Server error') },
    })
    renderApp('/profile')

    expect(await screen.findByText('Your profile could not be loaded')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Try again' })).toBeInTheDocument()
  })
})

describe('settings', () => {
  it('changes the password and keeps this device signed in', async () => {
    let change: RecordedRequest | undefined
    const { tokens } = signedInAs(TEST_USER, {
      'POST /api/v1/auth/change-password': (request) => {
        change = request
        tokens.set('rotated-token', TEST_USER)
        tokens.delete('session-token')
        return { status: 200, body: { ...TEST_TOKEN, access_token: 'rotated-token' } }
      },
    })
    const { user } = renderApp('/settings')

    await user.type(await screen.findByLabelText('Current password'), 'old password')
    await user.type(screen.getByLabelText('New password'), 'a brand new phrase')
    await user.type(screen.getByLabelText('Confirm new password'), 'a brand new phrase')
    await user.click(screen.getByRole('button', { name: 'Change password' }))

    expect(await screen.findByText('Password changed')).toBeInTheDocument()
    expect(change?.body).toEqual({
      current_password: 'old password',
      new_password: 'a brand new phrase',
    })
    expect(session.getToken()).toBe('rotated-token')
    expect(screen.getByRole('heading', { level: 1, name: 'Settings' })).toBeInTheDocument()
  })

  it('shows a wrong current password next to the field', async () => {
    signedInAs(TEST_USER, {
      'POST /api/v1/auth/change-password': {
        status: 422,
        body: errorBody('validation_error', 'Your current password is incorrect.', [
          { field: 'body.current_password', message: 'Your current password is incorrect.' },
        ]),
      },
    })
    const { user } = renderApp('/settings')

    await user.type(await screen.findByLabelText('Current password'), 'wrong')
    await user.type(screen.getByLabelText('New password'), 'a brand new phrase')
    await user.type(screen.getByLabelText('Confirm new password'), 'a brand new phrase')
    await user.click(screen.getByRole('button', { name: 'Change password' }))

    expect(await screen.findByText('Your current password is incorrect.')).toBeInTheDocument()
    expect(screen.getByLabelText('Current password')).toHaveAttribute('aria-invalid', 'true')
    expect(session.getToken()).toBe('session-token')
  })

  it('signs out on every device after confirmation', async () => {
    const { requests } = signedInAs(TEST_USER, {
      'POST /api/v1/auth/logout-all': { status: 204 },
    })
    const { user, router } = renderApp('/settings')

    await user.click(await screen.findByRole('button', { name: 'Sign out on every device' }))
    const dialog = within(screen.getByRole('dialog', { name: 'Sign out on every device?' }))
    await user.click(dialog.getByRole('button', { name: 'Sign out everywhere' }))

    expect(
      await screen.findByRole('heading', { level: 1, name: 'Welcome back' }),
    ).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/login')
    expect(requests.some((request) => request.path === '/api/v1/auth/logout-all')).toBe(true)
    expect(session.getToken()).toBeNull()
  })
})
