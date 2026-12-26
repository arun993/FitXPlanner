import type { MockResponse, RecordedRequest } from '@/test/mock-api'
import type {
  CalculatedFood,
  FoodCalculation,
  FoodCategory,
  FoodDetail,
  FoodQuantity,
  FoodSummary,
  NutrientAmounts,
} from '@/types/api'

// Shapes match backend/app/schemas/food.py. Values are IFCT 2017 and USDA SR28 rows as the
// seeded catalog stores them, so the arithmetic in assertions is realistic.

export const CATEGORIES: FoodCategory[] = [
  { id: 1, slug: 'cereals-millets', name: 'Cereals and millets', description: null },
  { id: 3, slug: 'cooked-dishes', name: 'Cooked dishes', description: null },
  { id: 4, slug: 'dairy', name: 'Milk and dairy', description: null },
  { id: 15, slug: 'packaged', name: 'Packaged foods', description: null },
]

export const RICE: FoodSummary = {
  id: 15,
  name: 'Rice, raw, milled',
  category: { id: 1, slug: 'cereals-millets', name: 'Cereals and millets' },
  kind: 'base',
  diet_class: 'vegan',
  preparation: 'raw',
  meal_role: 'staple',
  serving_unit: 'g',
  serving_size_g: 100,
  per_100g: {
    kcal: 356.4,
    protein_g: 7.94,
    carbs_g: 78.24,
    fat_g: 0.52,
    fibre_g: 2.81,
    sugar_g: 0.69,
    sodium_mg: 2.34,
    calcium_mg: 7.49,
    iron_mg: 0.65,
  },
  allergens: [],
  source: 'IFCT 2017 (ICMR-NIN)',
  is_common: true,
  is_own: false,
}

export const CURD: FoodSummary = {
  id: 505,
  name: 'Curd (plain yogurt, whole milk)',
  category: { id: 4, slug: 'dairy', name: 'Milk and dairy' },
  kind: 'base',
  diet_class: 'vegetarian',
  preparation: 'packaged',
  meal_role: 'dairy',
  serving_unit: 'g',
  serving_size_g: 100,
  per_100g: {
    kcal: 61,
    protein_g: 3.47,
    carbs_g: 4.66,
    fat_g: 3.25,
    fibre_g: 0,
    sugar_g: 4.66,
    sodium_mg: 46,
    calcium_mg: 121,
    iron_mg: 0.05,
  },
  allergens: ['milk'],
  source: 'USDA SR28',
  is_common: true,
  is_own: false,
}

export const COOKED_RICE: FoodSummary = {
  ...RICE,
  id: 517,
  name: 'Rice, white, cooked',
  category: { id: 3, slug: 'cooked-dishes', name: 'Cooked dishes' },
  kind: 'recipe',
  preparation: 'cooked',
  serving_unit: 'cup',
  serving_size_g: 158,
  per_100g: {
    kcal: 124.9,
    protein_g: 2.78,
    carbs_g: 27.41,
    fat_g: 0.18,
    fibre_g: 0.98,
    sugar_g: 0.24,
    sodium_mg: 0.8,
    calcium_mg: 2.6,
    iron_mg: 0.23,
  },
  source: 'FitPlanner recipe',
}

export const GHEE: FoodSummary = {
  ...RICE,
  id: 470,
  name: 'Ghee',
  category: { id: 11, slug: 'oils-fats', name: 'Oils and fats' },
  diet_class: 'vegetarian',
  meal_role: 'fat',
  serving_unit: 'tbsp',
  serving_size_g: 12.8,
  per_100g: {
    kcal: 884.3,
    protein_g: 0,
    carbs_g: 0,
    fat_g: 100,
    fibre_g: 0,
    sugar_g: 0,
    sodium_mg: 0,
    calcium_mg: 0,
    iron_mg: 0,
  },
  allergens: ['milk'],
}

export const SOURCE_REFS: Record<number, string> = {
  15: 'A015',
  505: 'NDB 01116',
  517: 'A015 + moisture NDB 20445',
  470: 'T013',
}

/** A food as GET /foods/{id} returns it. */
export function detailOf(food: FoodSummary, extra: Partial<FoodDetail> = {}): FoodDetail {
  return {
    ...food,
    aliases: [],
    source_ref: SOURCE_REFS[food.id] ?? null,
    notes: null,
    cost: null,
    recipe: null,
    ...extra,
  }
}

/** GET /foods: every food whose name contains the query (like the API, without aliases). */
export function searchRoute(foods: FoodSummary[]) {
  return (request: RecordedRequest): MockResponse => {
    const params = new URLSearchParams(request.search)
    const q = (params.get('q') ?? '').toLowerCase()
    const mine = params.get('mine') === 'true'
    const items = foods.filter(
      (food) => food.name.toLowerCase().includes(q) && (!mine || food.is_own),
    )
    const limit = Number(params.get('limit') ?? 20)
    return {
      status: 200,
      body: { items: items.slice(0, limit), total: items.length, limit, offset: 0 },
    }
  }
}

const OPTIONAL = ['sugar_g', 'sodium_mg', 'calcium_mg', 'iron_mg'] as const

/** POST /calculator/food, computed the way the API does: per 100 g × grams ÷ 100. */
export function calculatorRoute(foods: FoodSummary[], prices: Record<number, number> = {}) {
  return (request: RecordedRequest): MockResponse => {
    const { items } = request.body as { items: FoodQuantity[] }
    const results: CalculatedFood[] = items.map((item) => {
      const food = foods.find((candidate) => candidate.id === item.food_id)
      if (!food) throw new Error(`unknown food ${item.food_id} in the test`)
      const grams = item.quantity_g ?? (item.servings ?? 0) * food.serving_size_g
      const nutrients = Object.fromEntries(
        Object.entries(food.per_100g).map(([key, value]) => [
          key,
          value === null ? null : (value * grams) / 100,
        ]),
      ) as unknown as NutrientAmounts
      const price = prices[food.id]
      return {
        food,
        source_ref: SOURCE_REFS[food.id] ?? null,
        notes: null,
        quantity_g: grams,
        servings: grams / food.serving_size_g,
        nutrients,
        cost:
          price === undefined
            ? null
            : { is_estimate: true, inr: (price * grams) / 100, basis: 'Test prices' },
      }
    })
    const total = Object.fromEntries(
      Object.keys(results[0]?.nutrients ?? {}).map((key) => [
        key,
        results.reduce((sum, row) => sum + (row.nutrients[key as keyof NutrientAmounts] ?? 0), 0),
      ]),
    ) as unknown as NutrientAmounts
    const priced = results.filter((row) => row.cost)
    const body: FoodCalculation = {
      items: results,
      total,
      incomplete_nutrients: OPTIONAL.filter((key) =>
        results.some((row) => row.nutrients[key] === null),
      ),
      total_cost_inr: priced.length ? priced.reduce((sum, row) => sum + row.cost!.inr, 0) : null,
      unpriced_food_ids: results.filter((row) => !row.cost).map((row) => row.food.id),
    }
    return { status: 200, body }
  }
}
