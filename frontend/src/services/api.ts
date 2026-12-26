import type { ApiErrorBody, FieldError } from '@/types/api'

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '/api/v1').replace(/\/+$/, '')

/** Every failed request becomes an ApiError, so pages handle errors in one way. */
export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly details: unknown
  /** Raw response body (useful when an error response still carries data, e.g. /health 503). */
  readonly body: unknown

  constructor(status: number, code: string, message: string, details?: unknown, body?: unknown) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.details = details
    this.body = body
  }

  /** Field-level validation messages keyed by field name (without the "body." prefix). */
  get fieldErrors(): Record<string, string> {
    if (!Array.isArray(this.details)) return {}
    const result: Record<string, string> = {}
    for (const item of this.details as FieldError[]) {
      if (item && typeof item.field === 'string') {
        result[item.field.replace(/^body\./, '')] = item.message
      }
    }
    return result
  }
}

type QueryValue = string | number | boolean | null | undefined

export interface RequestOptions extends Omit<RequestInit, 'body'> {
  body?: unknown
  query?: Record<string, QueryValue>
}

interface ClientHooks {
  getToken: () => string | null
  onUnauthorized: () => void
}

const hooks: ClientHooks = {
  getToken: () => null,
  onUnauthorized: () => {},
}

/** Wire authentication into the client (called once by the auth provider). */
export function configureApiClient(next: Partial<ClientHooks>): void {
  Object.assign(hooks, next)
}

function buildUrl(path: string, query?: Record<string, QueryValue>): string {
  const url = `${API_BASE_URL}${path.startsWith('/') ? path : `/${path}`}`
  if (!query) return url
  const params = new URLSearchParams()
  for (const [key, value] of Object.entries(query)) {
    if (value !== undefined && value !== null && value !== '') params.set(key, String(value))
  }
  const queryString = params.toString()
  return queryString ? `${url}?${queryString}` : url
}

function isErrorBody(payload: unknown): payload is ApiErrorBody {
  return (
    typeof payload === 'object' &&
    payload !== null &&
    'error' in payload &&
    typeof (payload as ApiErrorBody).error?.message === 'string'
  )
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { body, query, headers, ...init } = options
  const requestHeaders = new Headers(headers)
  requestHeaders.set('Accept', 'application/json')
  if (body !== undefined) requestHeaders.set('Content-Type', 'application/json')

  // An explicit Authorization header (for example while verifying a new token) wins.
  const sessionToken = hooks.getToken()
  const usesSession = sessionToken !== null && !requestHeaders.has('Authorization')
  if (usesSession) requestHeaders.set('Authorization', `Bearer ${sessionToken}`)

  let response: Response
  try {
    response = await fetch(buildUrl(path, query), {
      ...init,
      headers: requestHeaders,
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') throw error
    throw new ApiError(
      0,
      'network_error',
      'Cannot reach the FitPlanner server. Check your connection.',
    )
  }

  if (response.status === 204) return undefined as T

  const payload: unknown = await response.json().catch(() => null)

  if (!response.ok) {
    // Only a rejected session token ends the session; a wrong password on the sign-in
    // form is an ordinary 401 that the form displays. If the token was replaced while the
    // request was in flight (guest upgrade, password change), the old token's 401 is stale.
    if (response.status === 401 && usesSession && hooks.getToken() === sessionToken) {
      hooks.onUnauthorized()
    }
    const error = isErrorBody(payload) ? payload.error : undefined
    throw new ApiError(
      response.status,
      error?.code ?? 'http_error',
      error?.message ?? `Request failed with status ${response.status}`,
      error?.details,
      payload,
    )
  }

  return payload as T
}

type Options = Omit<RequestOptions, 'method' | 'body'>

export const api = {
  get: <T>(path: string, options?: Options) => apiRequest<T>(path, { ...options, method: 'GET' }),
  post: <T>(path: string, body?: unknown, options?: Options) =>
    apiRequest<T>(path, { ...options, method: 'POST', body }),
  put: <T>(path: string, body?: unknown, options?: Options) =>
    apiRequest<T>(path, { ...options, method: 'PUT', body }),
  patch: <T>(path: string, body?: unknown, options?: Options) =>
    apiRequest<T>(path, { ...options, method: 'PATCH', body }),
  delete: <T = void>(path: string, options?: Options) =>
    apiRequest<T>(path, { ...options, method: 'DELETE' }),
}
