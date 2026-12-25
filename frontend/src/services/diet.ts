import { api } from '@/services/api'
import type { DietPlan, DietPlanPage, DietPlanUpdate } from '@/types/api'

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
