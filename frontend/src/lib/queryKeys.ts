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
/** Prefix of every diet plan query (current, one plan, history). */
export const DIET_QUERY_KEY = ['diet'] as const
export const CURRENT_PLAN_QUERY_KEY = ['diet', 'current'] as const
/** The saved plan the user follows (the dashboard). */
export const FOLLOWED_PLAN_QUERY_KEY = ['diet', 'followed'] as const
export function planQueryKey(id: number) {
  return [...DIET_QUERY_KEY, 'plan', id] as const
}
export const PLAN_HISTORY_QUERY_KEY = ['diet', 'history'] as const
/** Your prices; changing one changes every cost, so invalidate foods, plans and totals too. */
export const PRICES_QUERY_KEY = ['prices'] as const
export const BEST_VALUE_QUERY_KEY = ['foods', 'value'] as const
/** Prefix of every diary query (a day, a range of days). */
export const DIARY_QUERY_KEY = ['diary'] as const
export function diaryDayQueryKey(date: string) {
  return [...DIARY_QUERY_KEY, 'day', date] as const
}
/** Prefix of progress queries (history, summary). The summary also uses the diary. */
export const PROGRESS_QUERY_KEY = ['progress'] as const
/** Prefix of workout queries (the plan, completed workouts, the exercise library). */
export const WORKOUTS_QUERY_KEY = ['workouts'] as const
export const WORKOUT_PLAN_QUERY_KEY = ['workouts', 'plan'] as const
/** Prefix of grocery list queries. */
export const GROCERY_QUERY_KEY = ['grocery'] as const
/** Prefix of assistant queries (status and remaining questions, history). */
export const ASSISTANT_QUERY_KEY = ['assistant'] as const
