import { screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { session } from '@/lib/session'
import { errorBody, mockApi, type RecordedRequest } from '@/test/mock-api'
import { renderApp, TEST_TOKEN, TEST_USER } from '@/test/utils'

const meFor = (user: typeof TEST_USER) => (request: RecordedRequest) =>
  request.headers.get('Authorization') === `Bearer ${TEST_TOKEN.access_token}`
    ? { status: 200, body: user }
    : { status: 401, body: errorBody('not_authenticated', 'Not signed in') }

describe('sign-in page', () => {
  it('checks the form before sending anything', async () => {
    const requests = mockApi({})
    const { user } = renderApp('/login')

    await user.click(await screen.findByRole('button', { name: 'Sign in' }))

    expect(await screen.findByText('Enter your email address')).toBeInTheDocument()
    expect(screen.getByText('Enter your password')).toBeInTheDocument()
    expect(screen.getByLabelText('Email')).toHaveAttribute('aria-invalid', 'true')
    expect(requests).toHaveLength(0)
  })

  it('signs in and continues to the page in ?next=', async () => {
    const requests = mockApi({
      'POST /api/v1/auth/login': { status: 200, body: TEST_TOKEN },
      'GET /api/v1/auth/me': meFor(TEST_USER),
    })
    const { user, router } = renderApp('/login?next=%2Fgrocery')

    await user.type(await screen.findByLabelText('Email'), '  asha@example.com ')
    await user.type(screen.getByLabelText('Password'), 'correct horse battery')
    await user.click(screen.getByRole('button', { name: 'Sign in' }))

    expect(
      await screen.findByRole('heading', { level: 1, name: 'Grocery Planner' }),
    ).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/grocery')
    expect(requests[0]).toMatchObject({
      method: 'POST',
      path: '/api/v1/auth/login',
      body: { email: 'asha@example.com', password: 'correct horse battery' },
    })
    expect(session.getToken()).toBe(TEST_TOKEN.access_token)
  })

  it('shows the server message for wrong credentials', async () => {
    mockApi({
      'POST /api/v1/auth/login': {
        status: 401,
        body: errorBody('not_authenticated', 'Incorrect email or password'),
      },
    })
    const { user } = renderApp('/login')

    await user.type(await screen.findByLabelText('Email'), 'asha@example.com')
    await user.type(screen.getByLabelText('Password'), 'wrong password')
    await user.click(screen.getByRole('button', { name: 'Sign in' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Incorrect email or password')
    expect(session.getToken()).toBeNull()
    expect(screen.queryByText('Your session has ended')).not.toBeInTheDocument()
  })

  it('links to registration and keeps ?next=', async () => {
    renderApp('/login?next=%2Fdiet')

    expect(await screen.findByRole('link', { name: 'Create an account' })).toHaveAttribute(
      'href',
      '/register?next=%2Fdiet',
    )
  })
})

describe('registration page', () => {
  it('requires matching passwords of at least 8 characters', async () => {
    const requests = mockApi({})
    const { user } = renderApp('/register')

    await user.type(await screen.findByLabelText('Full name'), 'Asha Rao')
    await user.type(screen.getByLabelText('Email'), 'asha@example.com')
    await user.type(screen.getByLabelText('Password'), 'short')
    await user.type(screen.getByLabelText('Confirm password'), 'different')
    await user.click(screen.getByRole('button', { name: 'Create account' }))

    expect(await screen.findByText('Use at least 8 characters')).toBeInTheDocument()
    expect(requests).toHaveLength(0)

    await user.clear(screen.getByLabelText('Password'))
    await user.type(screen.getByLabelText('Password'), 'long enough phrase')
    await user.click(screen.getByRole('button', { name: 'Create account' }))
    expect(await screen.findByText('Passwords do not match')).toBeInTheDocument()
    expect(requests).toHaveLength(0)
  })

  it('creates the account and continues to onboarding', async () => {
    const requests = mockApi({
      'POST /api/v1/auth/register': { status: 201, body: TEST_TOKEN },
      'GET /api/v1/auth/me': meFor({ ...TEST_USER, has_profile: false }),
    })
    const { user, router } = renderApp('/register')

    await user.type(await screen.findByLabelText('Full name'), ' Asha Rao ')
    await user.type(screen.getByLabelText('Email'), 'asha@example.com')
    await user.type(screen.getByLabelText('Password'), 'long enough phrase')
    await user.type(screen.getByLabelText('Confirm password'), 'long enough phrase')
    await user.click(screen.getByRole('button', { name: 'Create account' }))

    expect(
      await screen.findByRole('heading', { level: 1, name: 'Set up your profile' }),
    ).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/onboarding')
    expect(requests[0].body).toEqual({
      full_name: 'Asha Rao',
      email: 'asha@example.com',
      password: 'long enough phrase',
    })
  })

  it('shows API validation messages next to the matching field', async () => {
    mockApi({
      'POST /api/v1/auth/register': {
        status: 422,
        body: errorBody('validation_error', 'Request validation failed', [
          { field: 'body.email', message: 'An account with this email already exists' },
        ]),
      },
    })
    const { user } = renderApp('/register')

    await user.type(await screen.findByLabelText('Full name'), 'Asha Rao')
    await user.type(screen.getByLabelText('Email'), 'asha@example.com')
    await user.type(screen.getByLabelText('Password'), 'long enough phrase')
    await user.type(screen.getByLabelText('Confirm password'), 'long enough phrase')
    await user.click(screen.getByRole('button', { name: 'Create account' }))

    expect(await screen.findByText('An account with this email already exists')).toBeInTheDocument()
    expect(screen.getByLabelText('Email')).toHaveAttribute('aria-invalid', 'true')
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })
})
