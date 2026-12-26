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
import type { CurrentUser, Profile, TokenResponse } from '@/types/api'

export const TEST_USER: CurrentUser = {
  id: 1,
  email: 'asha@example.com',
  full_name: 'Asha Rao',
  is_guest: false,
  has_profile: true,
  guest_expires_at: null,
}

export const TEST_GUEST: CurrentUser = {
  id: 2,
  email: null,
  full_name: 'Guest',
  is_guest: true,
  has_profile: true,
  guest_expires_at: '2027-01-24T09:00:00Z',
}

/** The sample profile a guest starts with (backend/app/data/sample_profile.py). */
export const TEST_PROFILE: Profile = {
  age: 21,
  gender: 'female',
  height_cm: 160,
  current_weight_kg: 52,
  body_fat_pct: null,
  activity_level: 'lightly_active',
  daily_activity: 'desk_or_study',
  workout_days_per_week: 3,
  workout_experience: 'beginner',
  fitness_goal: 'weight_gain',
  target_weight_kg: 56,
  diet_preference: 'vegetarian',
  daily_budget_inr: 150,
  meals_per_day: 5,
  is_pregnant_or_breastfeeding: false,
  has_medical_condition: false,
  allergies: [],
  preferred_foods: [],
  disliked_foods: [],
  updated_at: '2026-12-25T09:00:00Z',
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
