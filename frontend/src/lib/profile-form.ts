import { z } from '@/lib/zod'

import { crossFieldCheck, optionalNumber, requiredNumber } from '@/lib/validation'
import type { Profile, ProfileUpdate } from '@/types/api'

// Mirrors the API rules in backend/app/schemas/profile.py for instant feedback. Inputs are
// strings (what the browser gives); the schema turns them into numbers.

const choose = (what: string) => ({ error: `Choose ${what}` })

const profileFields = z.object({
  // Body
  age: requiredNumber('Enter your age', 13, 100, 'Age must be a whole number from 13 to 100', true),
  gender: z.enum(['male', 'female', 'other'], choose('an option')),
  height_cm: requiredNumber('Enter your height', 100, 250, 'Height must be 100 to 250 cm'),
  current_weight_kg: requiredNumber('Enter your weight', 25, 300, 'Weight must be 25 to 300 kg'),
  body_fat_pct: optionalNumber(3, 70, 'Body fat must be 3 to 70 %, or leave it empty'),

  // Lifestyle
  activity_level: z.enum(
    ['sedentary', 'lightly_active', 'moderately_active', 'very_active', 'extra_active'],
    choose('your activity level'),
  ),
  daily_activity: z.enum(
    ['desk_or_study', 'standing_or_walking', 'physically_demanding'],
    choose('what your day looks like'),
  ),
  workout_days_per_week: requiredNumber(
    'Enter how many days you work out',
    0,
    7,
    'Enter a whole number from 0 to 7',
    true,
  ),
  workout_experience: z.enum(['beginner', 'intermediate', 'advanced'], choose('your experience')),

  // Goal and diet
  fitness_goal: z.enum(
    ['weight_gain', 'weight_loss', 'muscle_building', 'weight_maintenance', 'general_fitness'],
    choose('a goal'),
  ),
  target_weight_kg: requiredNumber(
    'Enter your target weight',
    25,
    300,
    'Target weight must be 25 to 300 kg',
  ),
  diet_preference: z.enum(
    ['vegetarian', 'eggetarian', 'non_vegetarian', 'vegan'],
    choose('a diet type'),
  ),
  daily_budget_inr: requiredNumber(
    'Enter your daily food budget',
    1,
    10_000,
    'Budget must be ₹1 to ₹10,000 a day',
  ),
  meals_per_day: z.enum(['3', '4', '5'], choose('how many meals you eat')).transform(Number),

  // Health and foods
  allergies: z.array(
    z.enum([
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
    ]),
  ),
  is_pregnant_or_breastfeeding: z.boolean(),
  has_medical_condition: z.boolean(),
  // System foods and your own; the picker never offers one food for both lists.
  preferred_foods: z
    .array(z.object({ id: z.number(), name: z.string() }))
    .max(50, 'Choose at most 50 foods'),
  disliked_foods: z
    .array(z.object({ id: z.number(), name: z.string() }))
    .max(50, 'Choose at most 50 foods'),
})

type ProfileValues = z.output<typeof profileFields>

export const profileFormSchema = profileFields.check(
  crossFieldCheck<ProfileValues>((values, issue, failed) => {
    if (failed('fitness_goal', 'current_weight_kg', 'target_weight_kg')) return
    const { fitness_goal: goal, current_weight_kg: current, target_weight_kg: target } = values
    if (goal === 'weight_loss' && target >= current) {
      issue('target_weight_kg', 'For weight loss, the target must be below your current weight')
    }
    if (goal === 'weight_gain' && target <= current) {
      issue('target_weight_kg', 'For weight gain, the target must be above your current weight')
    }
  }),
)

/**
 * Validate as values change, never on blur. A blur-time error appearing (or disappearing)
 * moves the content under the pointer between mousedown and mouseup, so the click on the
 * next radio or the Continue button is lost. Found in the Chromium run (ROADMAP D32).
 * Errors wait briefly while the user is still typing; fixing a value clears its error at once.
 */
export const PROFILE_FORM_VALIDATION = { mode: 'onChange', delayError: 600 } as const

export type ProfileFormInput = z.input<typeof profileFormSchema>
export type ProfileFormOutput = z.output<typeof profileFormSchema>
export type ProfileField = keyof ProfileFormInput

/** The onboarding steps and the fields each one validates before moving on. */
export const PROFILE_STEPS: {
  id: string
  title: string
  description: string
  fields: ProfileField[]
}[] = [
  {
    id: 'body',
    title: 'Body',
    description: 'Used to estimate how much energy your body needs.',
    fields: ['age', 'gender', 'height_cm', 'current_weight_kg', 'body_fat_pct'],
  },
  {
    id: 'lifestyle',
    title: 'Lifestyle',
    description: 'Your activity sets how many calories you burn each day.',
    fields: ['activity_level', 'daily_activity', 'workout_days_per_week', 'workout_experience'],
  },
  {
    id: 'goal',
    title: 'Goal and diet',
    description: 'What you want to achieve, what you eat and what you can spend.',
    fields: [
      'fitness_goal',
      'target_weight_kg',
      'diet_preference',
      'daily_budget_inr',
      'meals_per_day',
    ],
  },
  {
    id: 'health',
    title: 'Health and foods',
    description: 'So FitPlanner never suggests something you cannot eat, and stays cautious.',
    fields: [
      'allergies',
      'is_pregnant_or_breastfeeding',
      'has_medical_condition',
      'preferred_foods',
      'disliked_foods',
    ],
  },
]

export const EMPTY_PROFILE_FORM: Partial<ProfileFormInput> = {
  age: '',
  height_cm: '',
  current_weight_kg: '',
  body_fat_pct: '',
  workout_days_per_week: '',
  target_weight_kg: '',
  daily_budget_inr: '',
  allergies: [],
  is_pregnant_or_breastfeeding: false,
  has_medical_condition: false,
  preferred_foods: [],
  disliked_foods: [],
}

export function profileToForm(profile: Profile): ProfileFormInput {
  return {
    age: String(profile.age),
    gender: profile.gender,
    height_cm: String(profile.height_cm),
    current_weight_kg: String(profile.current_weight_kg),
    body_fat_pct: profile.body_fat_pct === null ? '' : String(profile.body_fat_pct),
    activity_level: profile.activity_level,
    daily_activity: profile.daily_activity,
    workout_days_per_week: String(profile.workout_days_per_week),
    workout_experience: profile.workout_experience,
    fitness_goal: profile.fitness_goal,
    target_weight_kg: String(profile.target_weight_kg),
    diet_preference: profile.diet_preference,
    daily_budget_inr: String(profile.daily_budget_inr),
    meals_per_day: String(profile.meals_per_day) as ProfileFormInput['meals_per_day'],
    allergies: [...profile.allergies],
    is_pregnant_or_breastfeeding: profile.is_pregnant_or_breastfeeding,
    has_medical_condition: profile.has_medical_condition,
    preferred_foods: profile.preferred_foods.map(({ id, name }) => ({ id, name })),
    disliked_foods: profile.disliked_foods.map(({ id, name }) => ({ id, name })),
  }
}

/** The PUT body: the API takes food ids, the form keeps names too for display. */
export function formToUpdate(values: ProfileFormOutput): ProfileUpdate {
  const { preferred_foods: preferred, disliked_foods: disliked, ...rest } = values
  return {
    ...rest,
    is_pregnant_or_breastfeeding:
      values.gender === 'male' ? false : values.is_pregnant_or_breastfeeding,
    preferred_food_ids: preferred.map((food) => food.id),
    disliked_food_ids: disliked.map((food) => food.id),
  }
}

/** "preferred_food_ids" from the API is the "preferred_foods" picker in the form. */
export function profileFormField(apiField: string): string {
  return apiField.replace(/_food_ids$/, '_foods')
}

/** The onboarding step that holds `field`, for jumping to an error reported by the API. */
export function stepOfField(field: string): number {
  const index = PROFILE_STEPS.findIndex((step) => step.fields.includes(field as ProfileField))
  return index === -1 ? 0 : index
}

export const PROFILE_FIELDS = PROFILE_STEPS.flatMap((step) => step.fields)
