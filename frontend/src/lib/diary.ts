import { hasServing } from '@/lib/calculator'
import { formatNumber } from '@/lib/format'
import type { FoodSummary, PlanNutrients } from '@/types/api'

// Same limits as the API (backend/app/schemas/diary.py).
export const MIN_ENTRY_G = 1
export const MAX_ENTRY_G = 5000

export type AmountUnit = 'g' | 'serving'

/** What the user typed for an entry: a number of grams or of servings. */
export interface Amount {
  value: string
  unit: AmountUnit
}

/** One serving when the food has a household measure, otherwise 100 g. */
export function defaultAmount(food: FoodSummary): Amount {
  return hasServing(food) ? { value: '1', unit: 'serving' } : { value: '100', unit: 'g' }
}

/** Grams for an amount, to 0.1 g as the API stores them; null when it is not a number. */
export function amountGrams(food: FoodSummary, amount: Amount): number | null {
  const raw = amount.value.trim()
  const value = Number(raw)
  if (!raw || !Number.isFinite(value) || value <= 0) return null
  const grams = amount.unit === 'serving' ? value * food.serving_size_g : value
  return Math.round(grams * 10) / 10
}

export function amountError(food: FoodSummary, amount: Amount): string | null {
  if (!amount.value.trim()) return 'Enter an amount'
  const grams = amountGrams(food, amount)
  if (grams === null) return 'Enter a number above 0'
  if (grams < MIN_ENTRY_G) return `At least ${MIN_ENTRY_G} g`
  if (grams > MAX_ENTRY_G) return `At most ${formatNumber(MAX_ENTRY_G)} g`
  return null
}

/** The food's values per 100 g times the grams, as the API works out an entry. */
export function nutrientsFor(food: FoodSummary, grams: number): PlanNutrients {
  const factor = grams / 100
  const n = food.per_100g
  return {
    kcal: n.kcal * factor,
    protein_g: n.protein_g * factor,
    carbs_g: n.carbs_g * factor,
    fat_g: n.fat_g * factor,
    fibre_g: n.fibre_g * factor,
  }
}

/** "1,450 kcal left" or "120 kcal over". */
export function remainingText(remaining: number): string {
  const rounded = Math.round(remaining)
  return rounded >= 0
    ? `${formatNumber(rounded, 0)} kcal left`
    : `${formatNumber(-rounded, 0)} kcal over`
}

/** "Protein 12.5 g · Carbs 30 g · Fat 4 g" */
export function macroLine(n: PlanNutrients): string {
  return `Protein ${formatNumber(n.protein_g)} g · Carbs ${formatNumber(n.carbs_g)} g · Fat ${formatNumber(n.fat_g)} g`
}
