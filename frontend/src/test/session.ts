import { session } from '@/lib/session'
import { errorBody, mockApi, type MockResponse, type RecordedRequest } from '@/test/mock-api'
import type { CurrentUser } from '@/types/api'

type Route = MockResponse | ((request: RecordedRequest) => MockResponse)

/**
 * Starts a real session with token "session-token" and mocks GET /auth/me, which answers for
 * every token in `tokens`. Tests add tokens (after an upgrade or password change) or change
 * the user behind one (after onboarding) by editing the map.
 */
export function signedInAs(user: CurrentUser, routes: Record<string, Route> = {}) {
  const tokens = new Map<string, CurrentUser>([['session-token', user]])
  const requests = mockApi({
    'GET /api/v1/auth/me': (request) => {
      const token = request.headers.get('Authorization')?.replace('Bearer ', '') ?? ''
      const owner = tokens.get(token)
      return owner
        ? { status: 200, body: owner }
        : { status: 401, body: errorBody('not_authenticated', 'Session ended') }
    },
    ...routes,
  })
  session.start('session-token')
  return { requests, tokens }
}
