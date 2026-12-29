import { z } from '@/lib/zod'

import { energyFromMacros, energyMatchesMacros } from '@/lib/foods'
import { crossFieldCheck, optionalNumber, requiredNumber } from '@/lib/validation'
import type { CustomFoodInput, FoodDetail } from '@/types/api'

// Mirrors CustomFoodInput in backend/app/schemas/food.py for instant feedback; the API checks
// everything again. Inputs are strings (what the browser gives).

const ALLERGENS = [
  'milk',
  'egg',
  'peanut',
  'tree_nut',
  'soy',
  'gluten',
  'fish',
  'shellfish',
  'sesame',
  'mustard',
] as const

const grams = (what: string) => requiredNumber(`Enter the ${what}`, 0, 100, 'Enter 0 to 100 g')

const customFoodFields = z.object({
  name: z
    .string()
    .trim()
    .min(2, 'Enter a name (at least 2 characters)')
    .max(150, 'Use at most 150 characters'),
  category_slug: z.string().min(1, 'Choose a category'),
  diet_class: z.enum(['vegan', 'vegetarian', 'eggetarian', 'non_vegetarian'], {
    error: 'Choose who can eat it',
  }),
  preparation: z.enum(['packaged', 'raw', 'cooked']),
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
  serving_unit: z
    .string()
    .trim()
    .min(1, 'Enter a unit, for example bar, piece or cup')
    .max(30, 'Use at most 30 characters'),
  serving_size_g: requiredNumber('Enter the weight', 0.1, 2000, 'Enter 0.1 to 2,000 g'),
  kcal: requiredNumber('Enter the calories', 0, 900, 'Enter 0 to 900 kcal'),
  protein_g: grams('protein'),
  carbs_g: grams('carbohydrate'),
  fat_g: grams('fat'),
  fibre_g: optionalNumber(0, 100, 'Enter 0 to 100 g, or leave it empty'),
  sugar_g: optionalNumber(0, 100, 'Enter 0 to 100 g, or leave it empty'),
  sodium_mg: optionalNumber(0, 100_000, 'Enter 0 to 100,000 mg, or leave it empty'),
  calcium_mg: optionalNumber(0, 100_000, 'Enter 0 to 100,000 mg, or leave it empty'),
  iron_mg: optionalNumber(0, 1000, 'Enter 0 to 1,000 mg, or leave it empty'),
  allergens: z.array(z.enum(ALLERGENS)),
  price_inr: optionalNumber(0, 100_000, 'Enter ₹0 to ₹1,00,000, or leave it empty'),
  price_quantity_g: optionalNumber(0.1, 100_000, 'Enter 0.1 to 1,00,000 g, or leave it empty'),
  price_unit_label: z.string().trim().max(40, 'Use at most 40 characters'),
  source_ref: z.string().trim().max(100, 'Use at most 100 characters'),
  notes: z.string().trim().max(300, 'Use at most 300 characters'),
})

type CustomFoodValues = z.output<typeof customFoodFields>

export const customFoodFormSchema = customFoodFields.check(
  crossFieldCheck<CustomFoodValues>((values, issue, failed) => {
    const { protein_g: protein, carbs_g: carbs, fat_g: fat, kcal } = values
    const fibre = values.fibre_g ?? 0
    const macros = ['protein_g', 'carbs_g', 'fat_g'] as const

    if (!failed(...macros) && protein + carbs + fat > 101) {
      issue('fat_g', 'Protein, carbohydrate and fat cannot add up to more than 100 g')
    } else if (
      !failed(...macros, 'fibre_g', 'kcal') &&
      !energyMatchesMacros(kcal, protein, carbs, fat, fibre)
    ) {
      const expected = Math.round(energyFromMacros(protein, carbs, fat, fibre))
      issue(
        'kcal',
        `Calories do not match the macronutrients: 4 × protein + 4 × carbohydrate + 9 × fat + 2 × fibre = ${expected} kcal. Check the label.`,
      )
    }
    if (!failed('sugar_g', 'carbs_g') && values.sugar_g !== null && values.sugar_g > carbs) {
      issue('sugar_g', 'Sugar is part of carbohydrate, so it cannot be more than it')
    }
    if (
      !failed('price_inr', 'price_quantity_g') &&
      (values.price_inr === null) !== (values.price_quantity_g === null)
    ) {
      issue(
        values.price_inr === null ? 'price_inr' : 'price_quantity_g',
        'Enter both the price and the quantity it buys, or neither',
      )
    }
  }),
)

export type CustomFoodFormInput = z.input<typeof customFoodFormSchema>
export type CustomFoodFormOutput = z.output<typeof customFoodFormSchema>
export type CustomFoodField = keyof CustomFoodFormInput

export const CUSTOM_FOOD_FIELDS = Object.keys(customFoodFields.shape) as CustomFoodField[]

export const EMPTY_CUSTOM_FOOD: CustomFoodFormInput = {
  name: '',
  category_slug: 'packaged',
  diet_class: 'vegetarian',
  preparation: 'packaged',
  meal_role: 'other',
  serving_unit: 'g',
  serving_size_g: '100',
  kcal: '',
  protein_g: '',
  carbs_g: '',
  fat_g: '',
  fibre_g: '',
  sugar_g: '',
  sodium_mg: '',
  calcium_mg: '',
  iron_mg: '',
  allergens: [],
  price_inr: '',
  price_quantity_g: '',
  price_unit_label: '',
  source_ref: '',
  notes: '',
}

const text = (value: number | null) => (value === null ? '' : String(value))

export function foodToForm(food: FoodDetail): CustomFoodFormInput {
  const n = food.per_100g
  return {
    name: food.name,
    category_slug: food.category.slug,
    diet_class: food.diet_class,
    preparation: food.preparation,
    meal_role: food.meal_role,
    serving_unit: food.serving_unit,
    serving_size_g: String(food.serving_size_g),
    kcal: String(n.kcal),
    protein_g: String(n.protein_g),
    carbs_g: String(n.carbs_g),
    fat_g: String(n.fat_g),
    fibre_g: n.fibre_g === 0 ? '' : String(n.fibre_g),
    sugar_g: text(n.sugar_g),
    sodium_mg: text(n.sodium_mg),
    calcium_mg: text(n.calcium_mg),
    iron_mg: text(n.iron_mg),
    allergens: [...food.allergens],
    price_inr: text(food.cost?.price_inr ?? null),
    price_quantity_g: text(food.cost?.price_quantity_g ?? null),
    price_unit_label: food.cost?.price_unit_label ?? '',
    source_ref: food.source_ref ?? '',
    notes: food.notes ?? '',
  }
}

export function formToCustomFood(values: CustomFoodFormOutput): CustomFoodInput {
  return {
    name: values.name,
    category_slug: values.category_slug,
    diet_class: values.diet_class,
    preparation: values.preparation,
    meal_role: values.meal_role,
    serving_unit: values.serving_unit,
    serving_size_g: values.serving_size_g,
    per_100g: {
      protein_g: values.protein_g,
      carbs_g: values.carbs_g,
      fat_g: values.fat_g,
      fibre_g: values.fibre_g ?? 0,
      sugar_g: values.sugar_g,
      sodium_mg: values.sodium_mg,
      calcium_mg: values.calcium_mg,
      iron_mg: values.iron_mg,
      kcal: values.kcal,
    },
    allergens: values.allergens,
    price_inr: values.price_inr,
    price_quantity_g: values.price_quantity_g,
    price_unit_label: values.price_inr === null ? null : values.price_unit_label || null,
    source_ref: values.source_ref || null,
    notes: values.notes || null,
  }
}

/** "per_100g.kcal" from the API is the "kcal" box in the form. */
export function customFoodFormField(apiField: string): string {
  return apiField.replace(/^per_100g\./, '')
}
