import { formatNumber } from '@/lib/format'
import type {
  Allergen,
  DietPreference,
  FoodSummary,
  MealRole,
  NutrientAmounts,
  PreparationState,
} from '@/types/api'

/**
 * "1 cup (158 g)"; "1/2 cup (126 g)" when the unit has its own amount; "100 g" for foods
 * measured in grams.
 */
export function servingLabel(food: Pick<FoodSummary, 'serving_unit' | 'serving_size_g'>): string {
  const grams = `${formatNumber(food.serving_size_g)} g`
  if (food.serving_unit === 'g') return grams
  const unit = /^\d/.test(food.serving_unit) ? food.serving_unit : `1 ${food.serving_unit}`
  return `${unit} (${grams})`
}

/** "IFCT 2017 (ICMR-NIN), food code A015" */
export function sourceLabel(source: string, sourceRef: string | null): string {
  if (!sourceRef) return source
  if (source.startsWith('IFCT')) return `${source}, food code ${sourceRef}`
  if (source.startsWith('USDA')) return `${source}, ${sourceRef}`
  return `${source} (${sourceRef})`
}

export const DIET_CLASS_LABELS: Record<DietPreference, string> = {
  vegan: 'Vegan',
  vegetarian: 'Vegetarian',
  eggetarian: 'Contains egg',
  non_vegetarian: 'Non-vegetarian',
}

export const PREPARATION_LABELS: Record<PreparationState, string> = {
  raw: 'Raw',
  cooked: 'Cooked',
  packaged: 'Packaged',
}

export const MEAL_ROLE_LABELS: Record<MealRole, string> = {
  staple: 'Staple (rice, roti, millets)',
  protein: 'Protein (dal, paneer, eggs, meat)',
  dairy: 'Dairy (milk, curd)',
  vegetable: 'Vegetable',
  fruit: 'Fruit',
  fat: 'Fat or oil',
  mixed_dish: 'Mixed dish',
  beverage: 'Drink',
  other: 'Other',
}

export const ALLERGEN_LABELS: Record<Allergen, string> = {
  milk: 'milk',
  egg: 'egg',
  peanut: 'peanut',
  tree_nut: 'tree nuts',
  soy: 'soy',
  gluten: 'gluten',
  fish: 'fish',
  shellfish: 'shellfish',
  sesame: 'sesame',
  mustard: 'mustard',
}

/** Rows of a nutrition table, in display order. */
export const NUTRIENT_ROWS: {
  key: keyof NutrientAmounts
  label: string
  unit: 'kcal' | 'g' | 'mg'
  optional: boolean
}[] = [
  { key: 'kcal', label: 'Energy', unit: 'kcal', optional: false },
  { key: 'protein_g', label: 'Protein', unit: 'g', optional: false },
  { key: 'carbs_g', label: 'Carbohydrates', unit: 'g', optional: false },
  { key: 'fat_g', label: 'Fat', unit: 'g', optional: false },
  { key: 'fibre_g', label: 'Fibre', unit: 'g', optional: false },
  { key: 'sugar_g', label: 'Sugar', unit: 'g', optional: true },
  { key: 'sodium_mg', label: 'Sodium', unit: 'mg', optional: true },
  { key: 'calcium_mg', label: 'Calcium', unit: 'mg', optional: true },
  { key: 'iron_mg', label: 'Iron', unit: 'mg', optional: true },
]

/**
 * Share of energy from protein, carbohydrate and fat (4, 4 and 9 kcal per gram), in whole
 * percent. Null when the food has none of them.
 */
export function energySplit(
  amounts: Pick<NutrientAmounts, 'protein_g' | 'carbs_g' | 'fat_g'>,
): { protein: number; carbs: number; fat: number } | null {
  const protein = amounts.protein_g * 4
  const carbs = amounts.carbs_g * 4
  const fat = amounts.fat_g * 9
  const total = protein + carbs + fat
  if (total <= 0) return null
  return {
    protein: Math.round((protein / total) * 100),
    carbs: Math.round((carbs / total) * 100),
    fat: Math.round((fat / total) * 100),
  }
}

/** Atwater general factors, as the API checks custom foods (app/calculators/nutrition.py). */
export function energyFromMacros(protein: number, carbs: number, fat: number, fibre: number) {
  return 4 * protein + 4 * carbs + 9 * fat + 2 * fibre
}

export function energyMatchesMacros(
  kcal: number,
  protein: number,
  carbs: number,
  fat: number,
  fibre: number,
): boolean {
  const expected = energyFromMacros(protein, carbs, fat, fibre)
  return Math.abs(kcal - expected) <= Math.max(25, 0.2 * expected)
}

const DIET_RANK: Record<DietPreference, number> = {
  vegan: 0,
  vegetarian: 1,
  eggetarian: 2,
  non_vegetarian: 3,
}

/** A food fits a diet when its class is no stricter-ranked than the diet (app/core/enums.py). */
export function dietAllows(diet: DietPreference, foodClass: DietPreference): boolean {
  return DIET_RANK[foodClass] <= DIET_RANK[diet]
}

/** The search that lists your own custom foods and recipes. */
export const OWN_FOODS_PARAMS = { mine: true, limit: 50 } as const

export function editPath(food: Pick<FoodSummary, 'id' | 'kind'>): string {
  return food.kind === 'recipe'
    ? `/calculator/recipes/${food.id}/edit`
    : `/calculator/foods/${food.id}/edit`
}
