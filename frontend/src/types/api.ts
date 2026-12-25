/** Error envelope returned by every failed API request. */
export interface ApiErrorBody {
  error: {
    code: string
    message: string
    details?: unknown
  }
}

export interface FieldError {
  field: string
  message: string
}

export interface HealthResponse {
  status: 'ok' | 'degraded'
  app: string
  version: string
  environment: string
  database: 'ok' | 'unavailable'
  ai_assistant: 'configured' | 'not_configured'
}

// --- Authentication ------------------------------------------------------------------

export interface LoginRequest {
  email: string
  password: string
}

export interface RegisterRequest {
  full_name: string
  email: string
  password: string
}

/** Returned by POST /auth/login and POST /auth/register. */
export interface TokenResponse {
  access_token: string
  token_type: 'bearer'
  /** Lifetime of the access token in seconds. */
  expires_in: number
}

export interface ChangePasswordRequest {
  current_password: string
  new_password: string
}

/** GET /auth/me */
export interface CurrentUser {
  id: number
  /** Null for guest accounts. */
  email: string | null
  full_name: string
  is_guest: boolean
  /** False until onboarding is finished; the onboarding gate depends on it. */
  has_profile: boolean
  /** Guest accounts only: when the account and its data are deleted (ISO 8601). */
  guest_expires_at: string | null
}

// --- Profile (mirrors backend/app/core/enums.py and app/schemas/profile.py) -------------

export type Gender = 'male' | 'female' | 'other'
export type ActivityLevel =
  'sedentary' | 'lightly_active' | 'moderately_active' | 'very_active' | 'extra_active'
export type DailyActivity = 'desk_or_study' | 'standing_or_walking' | 'physically_demanding'
export type ExperienceLevel = 'beginner' | 'intermediate' | 'advanced'
export type FitnessGoal =
  'weight_gain' | 'weight_loss' | 'muscle_building' | 'weight_maintenance' | 'general_fitness'
export type DietPreference = 'vegetarian' | 'eggetarian' | 'non_vegetarian' | 'vegan'
export type Allergen =
  | 'milk'
  | 'egg'
  | 'peanut'
  | 'tree_nut'
  | 'soy'
  | 'gluten'
  | 'fish'
  | 'shellfish'
  | 'sesame'
  | 'mustard'

export interface ProfileData {
  age: number
  gender: Gender
  height_cm: number
  current_weight_kg: number
  body_fat_pct: number | null
  activity_level: ActivityLevel
  daily_activity: DailyActivity
  workout_days_per_week: number
  workout_experience: ExperienceLevel
  fitness_goal: FitnessGoal
  target_weight_kg: number
  diet_preference: DietPreference
  daily_budget_inr: number
  meals_per_day: number
  is_pregnant_or_breastfeeding: boolean
  has_medical_condition: boolean
}

/** PUT /profile replaces the whole profile. */
export interface ProfileUpdate extends ProfileData {
  allergies: Allergen[]
  preferred_food_ids: number[]
  disliked_food_ids: number[]
}

export interface FoodRef {
  id: number
  name: string
}

/** GET /profile and the PUT response. */
export interface Profile extends ProfileData {
  allergies: Allergen[]
  preferred_foods: FoodRef[]
  disliked_foods: FoodRef[]
  updated_at: string
}

// --- Body analysis (backend/app/schemas/body_analysis.py) ------------------------------

export type BmiCategory = 'underweight' | 'normal' | 'overweight' | 'obese'
export type AdvisorySeverity = 'info' | 'caution' | 'important'

export interface CalculationStep {
  key: string
  label: string
  formula: string
  value: number
  unit: string
  explanation: string
}

export interface Advisory {
  code: string
  severity: AdvisorySeverity
  message: string
}

export interface MacroTargets {
  protein_g: number
  carbs_g: number
  fat_g: number
  fibre_g: number
  protein_pct: number
  carbs_pct: number
  fat_pct: number
  protein_g_per_kg: number
  protein_reference_weight_kg: number
}

/** GET /calculator/body-analysis. Every figure is an estimate. */
export interface BodyAnalysis {
  bmi: {
    value: number
    /** Null under 18: adult categories do not apply. */
    who_category: BmiCategory | null
    asian_indian_category: BmiCategory | null
    healthy_weight_min_kg: number
    healthy_weight_max_kg: number
  }
  bmr_kcal: number
  bmr_katch_mcardle_kcal: number | null
  activity_factor: number
  tdee_kcal: number
  calorie_target_kcal: number
  calorie_adjustment_kcal: number
  expected_weekly_change_kg: number
  /** 0 at the target; null when this calorie target does not move towards it. */
  weeks_to_target: number | null
  /** Maintenance only: under 18, pregnant or breastfeeding, or a medical condition. */
  conservative_mode: boolean
  macros: MacroTargets
  steps: CalculationStep[]
  advisories: Advisory[]
  references: string[]
}
