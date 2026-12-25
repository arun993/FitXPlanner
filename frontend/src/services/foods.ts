import { api } from '@/services/api'
import type {
  CustomFoodInput,
  FoodCalculation,
  FoodCategory,
  FoodDetail,
  FoodPage,
  FoodQuantity,
  FoodSearchParams,
  FoodValuePage,
  RecipeInput,
  ValueMetric,
} from '@/types/api'

export function searchFoods(params: FoodSearchParams, signal?: AbortSignal): Promise<FoodPage> {
  return api.get<FoodPage>('/foods', { query: { ...params }, signal })
}

export function getFood(id: number, signal?: AbortSignal): Promise<FoodDetail> {
  return api.get<FoodDetail>(`/foods/${id}`, { signal })
}

export function getFoodCategories(signal?: AbortSignal): Promise<FoodCategory[]> {
  return api.get<FoodCategory[]>('/foods/categories', { signal })
}

export function saveCustomFood(body: CustomFoodInput, id?: number): Promise<FoodDetail> {
  return id === undefined
    ? api.post<FoodDetail>('/foods/custom', body)
    : api.put<FoodDetail>(`/foods/custom/${id}`, body)
}

export function saveRecipe(body: RecipeInput, id?: number): Promise<FoodDetail> {
  return id === undefined
    ? api.post<FoodDetail>('/foods/recipes', body)
    : api.put<FoodDetail>(`/foods/recipes/${id}`, body)
}

/** Deletes one of your custom foods or recipes. */
export function deleteOwnFood(food: { id: number; kind: 'custom' | 'recipe' }): Promise<void> {
  const collection = food.kind === 'recipe' ? 'recipes' : 'custom'
  return api.delete(`/foods/${collection}/${food.id}`)
}

export function calculateFoods(
  items: FoodQuantity[],
  signal?: AbortSignal,
): Promise<FoodCalculation> {
  return api.post<FoodCalculation>('/calculator/food', { items }, { signal })
}

/** Foods the user can eat with the most protein (or energy) per ₹, using their prices. */
export function getBestValue(
  metric: ValueMetric,
  limit = 8,
  signal?: AbortSignal,
): Promise<FoodValuePage> {
  return api.get<FoodValuePage>('/foods/value', { query: { metric, limit }, signal })
}
