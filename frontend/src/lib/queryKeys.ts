/** TanStack Query keys shared between modules. Mutations invalidate these after changes. */
export const CURRENT_USER_QUERY_KEY = ['auth', 'me'] as const
export const PROFILE_QUERY_KEY = ['profile'] as const
/** Derived from the profile: invalidate it whenever the profile is saved. */
export const BODY_ANALYSIS_QUERY_KEY = ['body-analysis'] as const
/** Prefix of every food search and food detail query: invalidate it after changing a food. */
export const FOODS_QUERY_KEY = ['foods'] as const
export const FOOD_CATEGORIES_QUERY_KEY = ['food-categories'] as const
/** Prefix of calculator results, which depend on the foods' values. */
export const FOOD_CALCULATION_QUERY_KEY = ['food-calculation'] as const
