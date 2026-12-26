import { api } from '@/services/api'
import type {
  ChangePasswordRequest,
  CurrentUser,
  LoginRequest,
  RegisterRequest,
  TokenResponse,
} from '@/types/api'

export function login(credentials: LoginRequest): Promise<TokenResponse> {
  return api.post<TokenResponse>('/auth/login', credentials)
}

export function registerAccount(details: RegisterRequest): Promise<TokenResponse> {
  return api.post<TokenResponse>('/auth/register', details)
}

/** A private guest account with an editable sample profile. */
export function startGuestSession(): Promise<TokenResponse> {
  return api.post<TokenResponse>('/auth/guest')
}

/** Turn the current guest account into a registered one, keeping its data. */
export function upgradeGuest(details: RegisterRequest): Promise<TokenResponse> {
  return api.post<TokenResponse>('/auth/upgrade', details)
}

/** Returns a new token for this session; every other session is signed out. */
export function changePassword(passwords: ChangePasswordRequest): Promise<TokenResponse> {
  return api.post<TokenResponse>('/auth/change-password', passwords)
}

/** Revokes every token of the account, including the current one. */
export function signOutEverywhere(): Promise<void> {
  return api.post<void>('/auth/logout-all')
}

/** Leave a guest account: it cannot be reopened, so it is deleted with its data. */
export function deleteGuestAccount(): Promise<void> {
  return api.delete<void>('/auth/guest')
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
