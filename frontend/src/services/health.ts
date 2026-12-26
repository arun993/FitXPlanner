import { api, ApiError } from '@/services/api'
import type { HealthResponse } from '@/types/api'

function isHealthResponse(value: unknown): value is HealthResponse {
  return typeof value === 'object' && value !== null && 'database' in value && 'status' in value
}

/** The API answers 503 with a normal health body when the database is down. */
export async function getHealth(signal?: AbortSignal): Promise<HealthResponse> {
  try {
    return await api.get<HealthResponse>('/health', { signal })
  } catch (error) {
    if (error instanceof ApiError && error.status === 503 && isHealthResponse(error.body)) {
      return error.body
    }
    throw error
  }
}
