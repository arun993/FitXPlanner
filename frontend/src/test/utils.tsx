import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter, RouterProvider } from 'react-router'
import { vi } from 'vitest'

import { AuthContext, type AuthContextValue } from '@/context/auth-context'
import { AuthProvider } from '@/context/AuthProvider'
import { ThemeProvider } from '@/context/ThemeProvider'
import { ToastProvider } from '@/context/ToastProvider'
import { routes } from '@/routes'
import type { CurrentUser, TokenResponse } from '@/types/api'

export const TEST_USER: CurrentUser = {
  id: 1,
  email: 'asha@example.com',
  full_name: 'Asha Rao',
  has_profile: true,
}

export const TEST_TOKEN: TokenResponse = {
  access_token: 'new-token',
  token_type: 'bearer',
  expires_in: 28_800,
}

export function createTestQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: { queries: { retry: false, gcTime: Infinity }, mutations: { retry: false } },
  })
}

/** An AuthContext value for rendering routes without the real AuthProvider. */
export function fakeAuth(overrides: Partial<AuthContextValue> = {}): AuthContextValue {
  return {
    status: 'authenticated',
    user: TEST_USER,
    error: null,
    signIn: vi.fn(async () => TEST_USER),
    signOut: vi.fn(),
    retry: vi.fn(),
    ...overrides,
  }
}

interface RenderAppOptions {
  /** A fake auth state; omit to run the real AuthProvider against a mocked fetch. */
  auth?: AuthContextValue
}

/** Renders the real route tree at `path`, inside every app provider. */
export function renderApp(path: string, { auth }: RenderAppOptions = {}) {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  const queryClient = createTestQueryClient()
  const user = userEvent.setup()
  const app = <RouterProvider router={router} />

  const view = render(
    <ThemeProvider>
      <QueryClientProvider client={queryClient}>
        <ToastProvider>
          {auth ? (
            <AuthContext value={auth}>{app}</AuthContext>
          ) : (
            <AuthProvider>{app}</AuthProvider>
          )}
        </ToastProvider>
      </QueryClientProvider>
    </ThemeProvider>,
  )
  return { ...view, router, queryClient, user }
}
