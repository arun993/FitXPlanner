import { COOKED_RICE, CURD, GHEE, RICE } from '@/test/fixtures/foods'
import type {
  DietPlan,
  DietPlanSummary,
  FoodSummary,
  MealType,
  PlanMeal,
  PlanNutrients,
} from '@/types/api'

// Plans shaped like backend/app/schemas/diet.py, with nutrients computed the API's way
// (per 100 g × grams) from the food fixtures.

export const TOOR_DAL: FoodSummary = {
  ...COOKED_RICE,
  id: 518,
  name: 'Toor dal, boiled',
  meal_role: 'protein',
  serving_unit: 'cup',
  serving_size_g: 168,
  per_100g: {
    kcal: 114.6,
    protein_g: 7.52,
    carbs_g: 19.13,
    fat_g: 0.54,
    fibre_g: 3.14,
    sugar_g: null,
    sodium_mg: null,
    calcium_mg: null,
    iron_mg: null,
  },
}

export const ATTA: FoodSummary = {
  ...RICE,
  id: 19,
  name: 'Wheat flour, atta',
  serving_unit: 'roti',
  serving_size_g: 30,
  allergens: ['gluten'],
  per_100g: { ...RICE.per_100g, kcal: 320.3, protein_g: 10.57, carbs_g: 64.17, fat_g: 1.53 },
}

/** ₹ per 100 g */
export const PRICES: Record<number, number> = {
  [CURD.id]: 8,
  [COOKED_RICE.id]: 1.93,
  [TOOR_DAL.id]: 5.54,
  [GHEE.id]: 65,
  [ATTA.id]: 4.8,
  [RICE.id]: 5.5,
}

let nextId = 100

function nutrients(food: FoodSummary, grams: number): PlanNutrients {
  const f = grams / 100
  const n = food.per_100g
  return {
    kcal: n.kcal * f,
    protein_g: n.protein_g * f,
    carbs_g: n.carbs_g * f,
    fat_g: n.fat_g * f,
    fibre_g: n.fibre_g * f,
  }
}

function sum(parts: PlanNutrients[]): PlanNutrients {
  return parts.reduce(
    (a, b) => ({
      kcal: a.kcal + b.kcal,
      protein_g: a.protein_g + b.protein_g,
      carbs_g: a.carbs_g + b.carbs_g,
      fat_g: a.fat_g + b.fat_g,
      fibre_g: a.fibre_g + b.fibre_g,
    }),
    { kcal: 0, protein_g: 0, carbs_g: 0, fat_g: 0, fibre_g: 0 },
  )
}

export function mealOf(
  mealType: MealType,
  name: string,
  targetKcal: number,
  foods: [FoodSummary, number][],
): PlanMeal {
  const items = foods.map(([food, grams]) => {
    const per100 = PRICES[food.id] ?? null
    return {
      id: (nextId += 1),
      food,
      quantity_g: grams,
      nutrients: nutrients(food, grams),
      cost_inr: per100 === null ? null : (per100 * grams) / 100,
      cost_per_100g_inr: per100,
      warnings: [],
    }
  })
  return {
    id: (nextId += 1),
    meal_type: mealType,
    name,
    template_key: null,
    target_kcal: targetKcal,
    items,
    totals: sum(items.map((item) => item.nutrients)),
    cost_inr: items.reduce((total, item) => total + (item.cost_inr ?? 0), 0),
  }
}

export function planOf(meals: PlanMeal[], changes: Partial<DietPlan> = {}): DietPlan {
  const cost = meals.reduce((total, meal) => total + meal.cost_inr, 0)
  return {
    id: 7,
    name: 'Vegetarian plan, 1,500 kcal a day',
    status: 'draft',
    is_active: false,
    created_at: '2026-12-25T09:00:00Z',
    updated_at: '2026-12-25T09:00:00Z',
    generation_seed: 1,
    targets: {
      kcal: 1500,
      protein_g: 60,
      carbs_g: 220,
      fat_g: 45,
      fibre_g: 25,
      daily_budget_inr: 150,
      diet_preference: 'vegetarian',
      fitness_goal: 'weight_gain',
    },
    meals,
    totals: sum(meals.map((meal) => meal.totals)),
    cost: {
      is_estimate: true,
      total_inr: cost,
      daily_budget_inr: 150,
      basis: 'Test prices',
      unpriced_food_ids: [],
    },
    warnings: [],
    targets_outdated: false,
    ...changes,
  }
}

export function samplePlan(changes: Partial<DietPlan> = {}): DietPlan {
  return planOf(
    [
      mealOf('breakfast', 'Curd rice', 450, [
        [COOKED_RICE, 200],
        [CURD, 150],
      ]),
      mealOf('lunch', 'Roti, toor dal and ghee', 600, [
        [ATTA, 90],
        [TOOR_DAL, 200],
        [GHEE, 5],
      ]),
      mealOf('dinner', 'Rice and dal', 450, [
        [COOKED_RICE, 200],
        [TOOR_DAL, 150],
      ]),
    ],
    changes,
  )
}

export function summaryOf(plan: DietPlan): DietPlanSummary {
  return {
    id: plan.id,
    name: plan.name,
    status: plan.status,
    is_active: plan.is_active,
    created_at: plan.created_at,
    meal_count: plan.meals.length,
    totals: plan.totals,
    cost_inr: plan.cost.total_inr,
    targets: plan.targets,
  }
}
