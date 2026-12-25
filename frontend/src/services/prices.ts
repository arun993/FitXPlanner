import { api } from '@/services/api'
import type { UserPrice } from '@/types/api'

export function listPrices(signal?: AbortSignal): Promise<UserPrice[]> {
  return api.get<UserPrice[]>('/prices', { signal })
}

/** Your price for a system food: `priceInr` buys `quantityG` grams (or ml). */
export function setPrice(foodId: number, priceInr: number, quantityG: number): Promise<UserPrice> {
  return api.put<UserPrice>(`/prices/${foodId}`, {
    price_inr: priceInr,
    price_quantity_g: quantityG,
  })
}

/** Back to FitPlanner's estimate. */
export function deletePrice(foodId: number): Promise<void> {
  return api.delete(`/prices/${foodId}`)
}
