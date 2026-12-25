/** Error envelope returned by every failed API request. */
export interface ApiErrorBody {
  error: {
    code: string
    message: string
    details?: unknown
  }
}

export interface FieldError {
  field: string
  message: string
}

export interface HealthResponse {
  status: 'ok' | 'degraded'
  app: string
  version: string
  environment: string
  database: 'ok' | 'unavailable'
  ai_assistant: 'configured' | 'not_configured'
}

// --- Authentication (endpoints arrive in Phase 3; see docs/ROADMAP.md) ------------------

export interface LoginRequest {
  email: string
  password: string
}

export interface RegisterRequest {
  full_name: string
  email: string
  password: string
}

/** Returned by POST /auth/login and POST /auth/register. */
export interface TokenResponse {
  access_token: string
  token_type: 'bearer'
  /** Lifetime of the access token in seconds. */
  expires_in: number
}

/** GET /auth/me */
export interface CurrentUser {
  id: number
  email: string
  full_name: string
  /** False until onboarding is finished; the onboarding gate depends on it. */
  has_profile: boolean
}
