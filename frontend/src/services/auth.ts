import { api } from '@/services/api'
import type { CurrentUser, LoginRequest, RegisterRequest, TokenResponse } from '@/types/api'

// The backend endpoints are built in Phase 3; this module defines the contract they follow.

export function login(credentials: LoginRequest): Promise<TokenResponse> {
  return api.post<TokenResponse>('/auth/login', credentials)
}

export function registerAccount(details: RegisterRequest): Promise<TokenResponse> {
  return api.post<TokenResponse>('/auth/register', details)
}

interface CurrentUserOptions {
  signal?: AbortSignal
  /** Check a token that is not the session token yet (used right after sign-in). */
  accessToken?: string
}

export function getCurrentUser({
  signal,
  accessToken,
}: CurrentUserOptions = {}): Promise<CurrentUser> {
  const headers = accessToken ? { Authorization: `Bearer ${accessToken}` } : undefined
  return api.get<CurrentUser>('/auth/me', { signal, headers })
}
