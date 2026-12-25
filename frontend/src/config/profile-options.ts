import type {
  ActivityLevel,
  Allergen,
  DailyActivity,
  DietPreference,
  ExperienceLevel,
  FitnessGoal,
  Gender,
} from '@/types/api'

export interface Option<T extends string> {
  value: T
  label: string
  description?: string
}

export const GENDER_OPTIONS: Option<Gender>[] = [
  { value: 'female', label: 'Female' },
  { value: 'male', label: 'Male' },
  { value: 'other', label: 'Other' },
]

export const ACTIVITY_LEVEL_OPTIONS: Option<ActivityLevel>[] = [
  { value: 'sedentary', label: 'Sedentary', description: 'Little or no exercise' },
  {
    value: 'lightly_active',
    label: 'Lightly active',
    description: 'Light exercise 1–3 days a week',
  },
  {
    value: 'moderately_active',
    label: 'Moderately active',
    description: 'Moderate exercise 3–5 days a week',
  },
  { value: 'very_active', label: 'Very active', description: 'Hard exercise 6–7 days a week' },
  {
    value: 'extra_active',
    label: 'Extra active',
    description: 'Hard daily training plus a physical job',
  },
]

export const DAILY_ACTIVITY_OPTIONS: Option<DailyActivity>[] = [
  { value: 'desk_or_study', label: 'Mostly sitting (desk work or studying)' },
  { value: 'standing_or_walking', label: 'On my feet (standing or walking)' },
  { value: 'physically_demanding', label: 'Physically demanding work' },
]

export const EXPERIENCE_OPTIONS: Option<ExperienceLevel>[] = [
  { value: 'beginner', label: 'Beginner (under 6 months)' },
  { value: 'intermediate', label: 'Intermediate (6 months to 2 years)' },
  { value: 'advanced', label: 'Advanced (over 2 years)' },
]

export const GOAL_OPTIONS: Option<FitnessGoal>[] = [
  { value: 'weight_gain', label: 'Weight gain', description: 'Gain weight steadily' },
  { value: 'weight_loss', label: 'Weight loss', description: 'Lose fat at a safe pace' },
  { value: 'muscle_building', label: 'Muscle building', description: 'Build strength and muscle' },
  { value: 'weight_maintenance', label: 'Maintenance', description: 'Stay at your current weight' },
  { value: 'general_fitness', label: 'General fitness', description: 'Feel fitter and eat better' },
]

export const DIET_OPTIONS: Option<DietPreference>[] = [
  { value: 'vegetarian', label: 'Vegetarian', description: 'No meat, fish or eggs' },
  { value: 'eggetarian', label: 'Eggetarian', description: 'Vegetarian plus eggs' },
  { value: 'non_vegetarian', label: 'Non-vegetarian', description: 'Includes meat and fish' },
  { value: 'vegan', label: 'Vegan', description: 'No animal products, including dairy' },
]

export const ALLERGEN_OPTIONS: Option<Allergen>[] = [
  { value: 'milk', label: 'Milk and dairy' },
  { value: 'egg', label: 'Eggs' },
  { value: 'peanut', label: 'Peanuts' },
  { value: 'tree_nut', label: 'Tree nuts' },
  { value: 'soy', label: 'Soy' },
  { value: 'gluten', label: 'Gluten (wheat, barley, rye)' },
  { value: 'fish', label: 'Fish' },
  { value: 'shellfish', label: 'Shellfish' },
  { value: 'sesame', label: 'Sesame' },
  { value: 'mustard', label: 'Mustard' },
]

export function optionLabel<T extends string>(options: Option<T>[], value: T): string {
  return options.find((option) => option.value === value)?.label ?? value
}
