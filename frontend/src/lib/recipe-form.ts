import { z } from '@/lib/zod'

import { crossFieldCheck, requiredNumber } from '@/lib/validation'
import type { FoodDetail, RecipeInput } from '@/types/api'

// Mirrors RecipeInput in backend/app/schemas/food.py and the yield rule in
// app/services/recipe_service.py. The API computes the nutrition; nothing is typed in.

/** The finished dish may weigh at most this many times its ingredients. */
export const MAX_YIELD_FACTOR = 10

const recipeFields = z.object({
  name: z
    .string()
    .trim()
    .min(2, 'Enter a name (at least 2 characters)')
    .max(150, 'Use at most 150 characters'),
  category_slug: z.string().min(1, 'Choose a category'),
  meal_role: z.enum([
    'staple',
    'protein',
    'dairy',
    'vegetable',
    'fruit',
    'fat',
    'mixed_dish',
    'beverage',
    'other',
  ]),
  ingredients: z
    .array(
      z.object({
        food_id: z.number(),
        name: z.string(),
        quantity_g: requiredNumber('Enter the grams', 0.1, 10_000, 'Enter 0.1 to 10,000 g'),
      }),
    )
    .min(1, 'Add at least one ingredient')
    .max(30, 'Use at most 30 ingredients'),
  total_yield_g: requiredNumber('Enter the cooked weight', 1, 50_000, 'Enter 1 to 50,000 g'),
  servings: requiredNumber(
    'Enter the number of servings',
    1,
    50,
    'Enter a whole number from 1 to 50',
    true,
  ),
  instructions: z.string().trim().max(5000, 'Use at most 5,000 characters'),
})

type RecipeValues = z.output<typeof recipeFields>

export const recipeFormSchema = recipeFields.check(
  crossFieldCheck<RecipeValues>((values, issue, failed) => {
    const raw = rawWeight(values.ingredients)
    if (!failed('ingredients', 'total_yield_g') && raw > 0) {
      if (values.total_yield_g > MAX_YIELD_FACTOR * raw) {
        issue(
          'total_yield_g',
          `At most ${MAX_YIELD_FACTOR} times the ingredients' weight (${raw} g). Add water or milk as an ingredient if you use them.`,
        )
      }
    }
    if (!failed('servings', 'total_yield_g') && values.servings > values.total_yield_g) {
      issue('servings', 'Each serving must weigh at least 1 g')
    }
  }),
)

export type RecipeFormInput = z.input<typeof recipeFormSchema>
export type RecipeFormOutput = z.output<typeof recipeFormSchema>

/** Sum of the ingredients' raw weights in grams; rows without a valid number count as 0. */
export function rawWeight(ingredients: { quantity_g: string | number }[]): number {
  const total = ingredients.reduce((sum, row) => {
    const grams = Number(row.quantity_g)
    return sum + (Number.isFinite(grams) && grams > 0 ? grams : 0)
  }, 0)
  return Math.round(total * 10) / 10
}

export const EMPTY_RECIPE: RecipeFormInput = {
  name: '',
  category_slug: 'cooked-dishes',
  meal_role: 'mixed_dish',
  ingredients: [],
  total_yield_g: '',
  servings: '1',
  instructions: '',
}

export function recipeToForm(food: FoodDetail): RecipeFormInput {
  const recipe = food.recipe
  return {
    name: food.name,
    category_slug: food.category.slug,
    meal_role: food.meal_role,
    ingredients: (recipe?.ingredients ?? []).map((row) => ({
      food_id: row.food_id,
      name: row.name,
      quantity_g: String(row.quantity_g),
    })),
    total_yield_g: recipe ? String(recipe.total_yield_g) : '',
    servings: recipe ? String(recipe.servings) : '1',
    instructions: recipe?.instructions ?? '',
  }
}

export function formToRecipe(values: RecipeFormOutput): RecipeInput {
  return {
    name: values.name,
    category_slug: values.category_slug,
    meal_role: values.meal_role,
    ingredients: values.ingredients.map((row) => ({
      food_id: row.food_id,
      quantity_g: row.quantity_g,
    })),
    total_yield_g: values.total_yield_g,
    servings: values.servings,
    instructions: values.instructions || null,
  }
}
