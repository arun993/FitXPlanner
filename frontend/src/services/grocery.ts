import { api } from '@/services/api'
import type { CustomGroceryItem, GroceryItemUpdate, GroceryList, LocalDate } from '@/types/api'

/** The list for a week, else the latest one; 404 when there is none. */
export function getGroceryList(weekStart?: LocalDate, signal?: AbortSignal): Promise<GroceryList> {
  return api.get<GroceryList>('/grocery', {
    query: weekStart ? { week_start: weekStart } : undefined,
    signal,
  })
}

/** 7 days of a plan (the followed plan unless one is named), as things to buy. */
export function generateGroceryList(
  weekStart: LocalDate,
  dietPlanId?: number,
): Promise<GroceryList> {
  return api.post<GroceryList>('/grocery/generate', {
    week_start: weekStart,
    ...(dietPlanId ? { diet_plan_id: dietPlanId } : {}),
  })
}

export function addGroceryItem(body: CustomGroceryItem): Promise<GroceryList> {
  return api.post<GroceryList>('/grocery/items', body)
}

export function updateGroceryItem(id: number, body: GroceryItemUpdate): Promise<GroceryList> {
  return api.put<GroceryList>(`/grocery/items/${id}`, body)
}

export function deleteGroceryItem(id: number): Promise<void> {
  return api.delete(`/grocery/items/${id}`)
}
