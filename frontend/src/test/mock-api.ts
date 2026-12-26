import { vi } from 'vitest'

export interface RecordedRequest {
  method: string
  path: string
  search: string
  headers: Headers
  body: unknown
}

export interface MockResponse {
  status: number
  body?: unknown
}

type MockRoute = MockResponse | ((request: RecordedRequest) => MockResponse)

export function errorBody(code: string, message: string, details: unknown = null) {
  return { error: { code, message, details } }
}

/**
 * Replaces fetch with a table keyed by "METHOD /path", e.g. "POST /api/v1/auth/login".
 * Unknown routes answer 404 with the API's error envelope. Returns the recorded requests.
 */
export function mockApi(routeTable: Record<string, MockRoute>): RecordedRequest[] {
  const requests: RecordedRequest[] = []
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init: RequestInit = {}) => {
    const url = new URL(input instanceof Request ? input.url : String(input), 'http://localhost')
    const request: RecordedRequest = {
      method: (init.method ?? 'GET').toUpperCase(),
      path: url.pathname,
      search: url.search,
      headers: new Headers(init.headers),
      body: typeof init.body === 'string' ? JSON.parse(init.body) : undefined,
    }
    requests.push(request)
    const route = routeTable[`${request.method} ${request.path}`]
    const result: MockResponse =
      route === undefined
        ? { status: 404, body: errorBody('not_found', 'Not Found') }
        : typeof route === 'function'
          ? route(request)
          : route
    return new Response(result.body === undefined ? null : JSON.stringify(result.body), {
      status: result.status,
      headers: { 'Content-Type': 'application/json' },
    })
  })
  vi.stubGlobal('fetch', fetchMock)
  return requests
}
