/** TanStack Query keys shared between modules. Mutations invalidate these after changes. */
export const CURRENT_USER_QUERY_KEY = ['auth', 'me'] as const
export const PROFILE_QUERY_KEY = ['profile'] as const
