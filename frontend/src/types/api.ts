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
