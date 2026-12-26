import { beforeEach, describe, expect, it, vi } from 'vitest'

import { api, ApiError, configureApiClient } from '@/services/api'
import { errorBody, mockApi } from '@/test/mock-api'

const onUnauthorized = vi.fn()
let sessionToken: string | null = null

beforeEach(() => {
  sessionToken = null
  onUnauthorized.mockReset()
  configureApiClient({ getToken: () => sessionToken, onUnauthorized })
})

describe('apiRequest', () => {
  it('sends JSON with the session token', async () => {
    sessionToken = 'session-token'
    const requests = mockApi({ 'POST /api/v1/foods/custom': { status: 201, body: { id: 7 } } })

    await expect(api.post('/foods/custom', { name: 'Soya chunks' })).resolves.toEqual({ id: 7 })

    expect(requests[0].headers.get('Authorization')).toBe('Bearer session-token')
    expect(requests[0].headers.get('Content-Type')).toBe('application/json')
    expect(requests[0].body).toEqual({ name: 'Soya chunks' })
  })

  it('builds query strings and skips empty values', async () => {
    const requests = mockApi({ 'GET /api/v1/foods': { status: 200, body: [] } })

    await api.get('/foods', { query: { q: 'dal', page: 2, category: '', owner: undefined } })

    expect(requests[0].search).toBe('?q=dal&page=2')
  })

  it('turns the error envelope into an ApiError with field messages', async () => {
    mockApi({
      'POST /api/v1/auth/register': {
        status: 422,
        body: errorBody('validation_error', 'Request validation failed', [
          { field: 'body.email', message: 'value is not a valid email address' },
        ]),
      },
    })

    const error = await api.post('/auth/register', {}).catch((caught: unknown) => caught)

    expect(error).toBeInstanceOf(ApiError)
    expect(error).toMatchObject({ status: 422, code: 'validation_error' })
    expect((error as ApiError).fieldErrors).toEqual({ email: 'value is not a valid email address' })
  })

  it('reports an unreachable server as a network error', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))

    const error = await api.get('/health').catch((caught: unknown) => caught)

    expect(error).toMatchObject({ status: 0, code: 'network_error' })
  })

  it('ends the session when the session token is rejected', async () => {
    sessionToken = 'expired-token'
    mockApi({
      'GET /api/v1/auth/me': { status: 401, body: errorBody('not_authenticated', 'Expired') },
    })

    await expect(api.get('/auth/me')).rejects.toBeInstanceOf(ApiError)

    expect(onUnauthorized).toHaveBeenCalledTimes(1)
  })

  it('treats a 401 without a session token as an ordinary error (wrong password)', async () => {
    mockApi({
      'POST /api/v1/auth/login': {
        status: 401,
        body: errorBody('not_authenticated', 'Incorrect email or password'),
      },
    })

    await expect(api.post('/auth/login', {})).rejects.toMatchObject({
      message: 'Incorrect email or password',
    })
    expect(onUnauthorized).not.toHaveBeenCalled()
  })

  it('ignores a 401 for a token that was replaced while the request was in flight', async () => {
    sessionToken = 'guest-token'
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => {
        sessionToken = 'upgraded-token' // the upgrade finished first
        return new Response(JSON.stringify(errorBody('not_authenticated', 'Ended')), {
          status: 401,
        })
      }),
    )

    await expect(api.get('/profile')).rejects.toBeInstanceOf(ApiError)

    expect(onUnauthorized).not.toHaveBeenCalled()
  })

  it('lets an explicit Authorization header win over the session token', async () => {
    sessionToken = 'old-token'
    const requests = mockApi({ 'GET /api/v1/auth/me': { status: 401, body: errorBody('x', 'No') } })

    await api.get('/auth/me', { headers: { Authorization: 'Bearer candidate' } }).catch(() => null)

    expect(requests[0].headers.get('Authorization')).toBe('Bearer candidate')
    expect(onUnauthorized).not.toHaveBeenCalled()
  })
})
