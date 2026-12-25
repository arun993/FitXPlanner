import { formatNumber } from '@/lib/format'
import type {
  DietPlan,
  DietPlanUpdate,
  FoodSummary,
  MealType,
  PlanNutrients,
  PlanStatus,
} from '@/types/api'

export const MEAL_LABELS: Record<MealType, string> = {
  breakfast: 'Breakfast',
  mid_morning_snack: 'Mid-morning snack',
  lunch: 'Lunch',
  evening_snack: 'Evening snack',
  dinner: 'Dinner',
}

/** One food in a plan while the user edits it. `quantity` is what they typed. */
export interface EditableItem {
  key: string
  /** The saved item's id; null until a newly added food is saved. */
  id: number | null
  food: FoodSummary
  quantity: string
  costPer100g: number | null
  warnings: string[]
}

export interface EditableMeal {
  mealType: MealType
  name: string
  targetKcal: number
  items: EditableItem[]
}

// Same limits as the API (backend/app/schemas/diet.py).
export const MIN_ITEM_G = 1
export const MAX_ITEM_G = 2000

let nextKey = 0
const newKey = () => `item-${(nextKey += 1)}`

export function planToEditable(plan: DietPlan): EditableMeal[] {
  return plan.meals.map((meal) => ({
    mealType: meal.meal_type,
    name: meal.name,
    targetKcal: meal.target_kcal,
    items: meal.items.map((item) => ({
      key: `saved-${item.id}`,
      id: item.id,
      food: item.food,
      quantity: String(item.quantity_g),
      costPer100g: item.cost_per_100g_inr,
      warnings: item.warnings,
    })),
  }))
}

/** A food added while editing: one serving, or 100 g for foods measured in grams. */
export function newEditableItem(food: FoodSummary, costPer100g: number | null): EditableItem {
  return {
    key: newKey(),
    id: null,
    food,
    quantity: String(food.serving_unit === 'g' ? 100 : food.serving_size_g),
    costPer100g,
    warnings: [],
  }
}

export function quantityError(quantity: string): string | null {
  const raw = quantity.trim()
  const value = Number(raw)
  if (!raw) return 'Enter the grams'
  if (!Number.isFinite(value) || value < MIN_ITEM_G || value > MAX_ITEM_G) {
    return `Enter ${MIN_ITEM_G} to ${formatNumber(MAX_ITEM_G)} g`
  }
  return null
}

const grams = (item: EditableItem) => (quantityError(item.quantity) ? 0 : Number(item.quantity))

/** The food's composition per 100 g multiplied by the grams, as the API computes it. */
export function itemNutrients(item: EditableItem): PlanNutrients {
  const factor = grams(item) / 100
  const n = item.food.per_100g
  return {
    kcal: n.kcal * factor,
    protein_g: n.protein_g * factor,
    carbs_g: n.carbs_g * factor,
    fat_g: n.fat_g * factor,
    fibre_g: n.fibre_g * factor,
  }
}

export function itemCost(item: EditableItem): number | null {
  return item.costPer100g === null ? null : (item.costPer100g * grams(item)) / 100
}

export function addNutrients(parts: PlanNutrients[]): PlanNutrients {
  return parts.reduce(
    (sum, part) => ({
      kcal: sum.kcal + part.kcal,
      protein_g: sum.protein_g + part.protein_g,
      carbs_g: sum.carbs_g + part.carbs_g,
      fat_g: sum.fat_g + part.fat_g,
      fibre_g: sum.fibre_g + part.fibre_g,
    }),
    { kcal: 0, protein_g: 0, carbs_g: 0, fat_g: 0, fibre_g: 0 },
  )
}

export function mealTotals(meal: EditableMeal): PlanNutrients {
  return addNutrients(meal.items.map(itemNutrients))
}

export function mealCost(meal: EditableMeal): number {
  return meal.items.reduce((sum, item) => sum + (itemCost(item) ?? 0), 0)
}

export function hasErrors(meals: EditableMeal[]): boolean {
  return meals.some(
    (meal) => meal.items.length === 0 || meal.items.some((item) => quantityError(item.quantity)),
  )
}

export function toUpdate(
  plan: Pick<DietPlan, 'name'>,
  meals: EditableMeal[],
  changes: { name?: string; status: PlanStatus; is_active: boolean },
): DietPlanUpdate {
  return {
    name: changes.name ?? plan.name,
    status: changes.status,
    is_active: changes.is_active,
    meals: meals.map((meal) => ({
      meal_type: meal.mealType,
      items: meal.items.map((item) => ({
        food_id: item.food.id,
        quantity_g: Math.round(Number(item.quantity) * 10) / 10,
      })),
    })),
  }
}

/** Foods and grams only, to tell whether the user changed anything. */
export function mealsSignature(meals: EditableMeal[]): string {
  return JSON.stringify(
    meals.map((meal) => meal.items.map((item) => [item.food.id, item.quantity.trim()])),
  )
}

const DRY_CATEGORIES = new Set(['cereals-millets', 'pulses-legumes', 'nuts-seeds'])
const RAW_CATEGORIES = new Set(['vegetables', 'fruits', 'meat-poultry', 'fish-seafood', 'eggs'])

/**
 * How the grams are meant, since plans mix cooked dal with raw vegetables and dry oats:
 * "flour for 3 rotis", "2 × egg", "cooked weight", "raw weight" or "dry weight".
 */
export function portionNote(food: FoodSummary, quantity: number): string | null {
  const notes: string[] = []
  const count = food.serving_unit !== 'g' ? quantity / food.serving_size_g : 0
  const whole = Math.round(count) >= 1 && Math.abs(count - Math.round(count)) < 0.01
  if (food.serving_unit === 'roti') {
    // A roti serving is the flour for one roti (backend/app/data/foods/catalog.py).
    return whole
      ? `flour for ${Math.round(count)} roti${Math.round(count) > 1 ? 's' : ''}`
      : 'flour'
  }
  if (whole) notes.push(`${Math.round(count)} × ${food.serving_unit}`)
  if (food.preparation === 'cooked') notes.push('cooked weight')
  else if (food.preparation === 'raw' && DRY_CATEGORIES.has(food.category.slug)) {
    notes.push('dry weight')
  } else if (food.preparation === 'raw' && RAW_CATEGORIES.has(food.category.slug)) {
    notes.push('raw weight')
  }
  return notes.length ? notes.join(' · ') : null
}

const MINUS = '\u2212'

/** "+12 kcal", "−3.5 g", "no change": a difference shown next to an option. */
export function formatChange(value: number, unit: string, digits = 0): string {
  const rounded = Number(value.toFixed(digits))
  if (rounded === 0) return 'no change'
  const sign = rounded > 0 ? '+' : MINUS
  return `${sign}${formatNumber(Math.abs(rounded), digits)} ${unit}`
}

/** "₹12 cheaper", "₹5 more", "same cost", or "price unknown". */
export function formatCostChange(value: number | null): string {
  if (value === null) return 'price unknown'
  const rupees = Math.round(value)
  if (rupees === 0) return 'about the same cost'
  return rupees < 0 ? `₹${formatNumber(-rupees, 0)} cheaper` : `₹${formatNumber(rupees, 0)} more`
}

/** A key that changes whenever the saved plan changes, for restarting the editor. */
export function planVersion(plan: DietPlan): string {
  const foods = plan.meals.map((meal) => meal.items.map((i) => `${i.food.id}:${i.quantity_g}`))
  return `${plan.id}-${plan.updated_at}-${JSON.stringify(foods)}-${plan.name}-${plan.status}`
}
