import type { FoodQuantity, FoodSummary } from '@/types/api'

/** One row of the calorie calculator. `amount` is what the user typed. */
export interface CalculatorItem {
  key: string
  food: FoodSummary
  amount: string
  unit: 'g' | 'serving'
}

// Same limits as the API (backend/app/schemas/food.py, FoodQuantity).
const MAX_GRAMS = 5000
const MAX_SERVINGS = 50

export function hasServing(food: Pick<FoodSummary, 'serving_unit'>): boolean {
  return food.serving_unit !== 'g'
}

/** A new row: one serving when the food has a household measure, otherwise 100 g. */
export function newItem(food: FoodSummary): CalculatorItem {
  return {
    key: `${food.id}-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    food,
    amount: hasServing(food) ? '1' : '100',
    unit: hasServing(food) ? 'serving' : 'g',
  }
}

export function amountError(item: CalculatorItem): string | null {
  const raw = item.amount.trim()
  const value = Number(raw)
  if (!raw) return 'Enter an amount'
  if (!Number.isFinite(value) || value <= 0) return 'Enter a number above 0'
  if (item.unit === 'g' && value > MAX_GRAMS) return `At most ${MAX_GRAMS} g`
  if (item.unit === 'serving' && value > MAX_SERVINGS) return `At most ${MAX_SERVINGS} servings`
  return null
}

export function toQuantity(item: CalculatorItem): FoodQuantity {
  const value = Number(item.amount)
  return item.unit === 'g'
    ? { food_id: item.food.id, quantity_g: value }
    : { food_id: item.food.id, servings: value }
}

export function storageKey(userId: number): string {
  return `fitplanner.calculator.${userId}`
}

/** Rows saved for this tab, so leaving the page (to add a food, say) keeps them. */
export function loadItems(userId: number): CalculatorItem[] {
  try {
    const stored: unknown = JSON.parse(sessionStorage.getItem(storageKey(userId)) ?? '[]')
    return Array.isArray(stored) ? (stored as CalculatorItem[]) : []
  } catch {
    return []
  }
}

export function saveItems(userId: number, items: CalculatorItem[]): void {
  try {
    sessionStorage.setItem(storageKey(userId), JSON.stringify(items))
  } catch {
    // Storage full or blocked: the calculator still works, it just forgets on reload.
  }
}
