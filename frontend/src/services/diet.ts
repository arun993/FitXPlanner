import { api } from '@/services/api'
import type {
  DietPlan,
  DietPlanPage,
  DietPlanUpdate,
  FoodAlternatives,
  MealOptions,
  MealType,
} from '@/types/api'

/** A new draft plan from the profile; it replaces the previous unsaved plan. */
export function generatePlan(seed?: number): Promise<DietPlan> {
  return api.post<DietPlan>('/diet/generate', seed === undefined ? undefined : { seed })
}

/**
 * The unsaved plan, else the current saved plan; 404 when there is none. With `savedOnly`,
 * only the saved plan the user follows (the dashboard ignores plans still being tried).
 */
export function getCurrentPlan(signal?: AbortSignal, savedOnly = false): Promise<DietPlan> {
  return api.get<DietPlan>('/diet/current', {
    signal,
    query: savedOnly ? { saved: true } : undefined,
  })
}

export function getPlan(id: number, signal?: AbortSignal): Promise<DietPlan> {
  return api.get<DietPlan>(`/diet/${id}`, { signal })
}

export function getPlanHistory(
  params: { limit?: number; offset?: number } = {},
  signal?: AbortSignal,
): Promise<DietPlanPage> {
  return api.get<DietPlanPage>('/diet/history', { query: params, signal })
}

export function updatePlan(id: number, body: DietPlanUpdate): Promise<DietPlan> {
  return api.put<DietPlan>(`/diet/${id}`, body)
}

export function deletePlan(id: number): Promise<void> {
  return api.delete(`/diet/${id}`)
}

/** Other meals for one slot, sized for what the rest of the day leaves, best fit first. */
export function getMealOptions(
  planId: number,
  mealType: MealType,
  signal?: AbortSignal,
): Promise<MealOptions> {
  return api.get<MealOptions>(`/diet/${planId}/meals/${mealType}/options`, { signal })
}

export function replaceMeal(
  planId: number,
  mealType: MealType,
  templateKey: string,
): Promise<DietPlan> {
  return api.post<DietPlan>(`/diet/${planId}/replace-meal`, {
    meal_type: mealType,
    template_key: templateKey,
  })
}

/** Foods that could take an item's place, cheapest first. */
export function getFoodAlternatives(
  planId: number,
  itemId: number,
  signal?: AbortSignal,
): Promise<FoodAlternatives> {
  return api.get<FoodAlternatives>(`/diet/${planId}/items/${itemId}/alternatives`, { signal })
}

export function replaceFood(planId: number, itemId: number, foodId: number): Promise<DietPlan> {
  return api.post<DietPlan>(`/diet/${planId}/items/${itemId}/replace`, { food_id: foodId })
}
