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

// --- Foods and the calorie calculator (backend/app/schemas/food.py) --------------------

export type FoodKind = 'base' | 'custom' | 'recipe'
export type PreparationState = 'raw' | 'cooked' | 'packaged'
export type MealRole =
  | 'staple'
  | 'protein'
  | 'dairy'
  | 'vegetable'
  | 'fruit'
  | 'fat'
  | 'mixed_dish'
  | 'beverage'
  | 'other'

export interface FoodCategory {
  id: number
  slug: string
  name: string
  description: string | null
}

export type CategoryRef = Omit<FoodCategory, 'description'>

/** Per 100 g of edible portion; optional values are null when the source does not list them. */
export interface NutrientsPer100g {
  kcal: number
  protein_g: number
  carbs_g: number
  fat_g: number
  fibre_g: number
  sugar_g: number | null
  sodium_mg: number | null
  calcium_mg: number | null
  iron_mg: number | null
}

/** Absolute amounts for a quantity of food. */
export type NutrientAmounts = NutrientsPer100g

/** An estimated cost from editable prices, never a market price. */
export interface CostEstimate {
  is_estimate: true
  basis: string
  per_100g_inr: number
  per_serving_inr: number
  /** The stored price, e.g. ₹70 buys 1030 g ("1 litre"); null for dishes. */
  price_inr: number | null
  price_quantity_g: number | null
  price_unit_label: string | null
  /** Your own price is used instead of FitPlanner's estimate. */
  is_your_price: boolean
}

export interface FoodSummary {
  id: number
  name: string
  category: CategoryRef
  kind: FoodKind
  diet_class: DietPreference
  preparation: PreparationState
  meal_role: MealRole
  serving_unit: string
  serving_size_g: number
  per_100g: NutrientsPer100g
  allergens: Allergen[]
  source: string
  is_common: boolean
  /** Your own custom food or recipe. */
  is_own: boolean
}

export interface RecipeIngredient {
  food_id: number
  name: string
  quantity_g: number
}

export interface FoodDetail extends FoodSummary {
  aliases: string[]
  source_ref: string | null
  notes: string | null
  cost: CostEstimate | null
  recipe: {
    total_yield_g: number
    servings: number
    instructions: string | null
    ingredients: RecipeIngredient[]
  } | null
}

export interface FoodPage {
  items: FoodSummary[]
  total: number
  limit: number
  offset: number
}

export interface FoodSearchParams {
  q?: string
  category?: string
  diet?: DietPreference
  kind?: FoodKind
  mine?: boolean
  limit?: number
  offset?: number
}

/** POST /foods/custom and PUT /foods/custom/{id}. Values per 100 g. */
export interface CustomFoodInput {
  name: string
  category_slug: string
  diet_class: DietPreference
  preparation: PreparationState
  meal_role: MealRole
  serving_unit: string
  serving_size_g: number
  per_100g: {
    protein_g: number
    carbs_g: number
    fat_g: number
    fibre_g: number
    sugar_g: number | null
    sodium_mg: number | null
    calcium_mg: number | null
    iron_mg: number | null
    kcal: number
  }
  allergens: Allergen[]
  price_inr: number | null
  price_quantity_g: number | null
  price_unit_label: string | null
  source_ref: string | null
  notes: string | null
}

/** POST /foods/recipes and PUT /foods/recipes/{id}. Nutrition is computed by the server. */
export interface RecipeInput {
  name: string
  category_slug: string
  meal_role: MealRole
  ingredients: { food_id: number; quantity_g: number }[]
  total_yield_g: number
  servings: number
  instructions: string | null
}

/** One food for the calculator: grams or servings, not both. */
export type FoodQuantity =
  | { food_id: number; quantity_g: number; servings?: never }
  | { food_id: number; servings: number; quantity_g?: never }

export interface CalculatedFood {
  food: FoodSummary
  source_ref: string | null
  notes: string | null
  quantity_g: number
  servings: number
  nutrients: NutrientAmounts
  cost: { is_estimate: true; inr: number; basis: string } | null
}

/** POST /calculator/food */
export interface FoodCalculation {
  items: CalculatedFood[]
  total: NutrientAmounts
  /** Optional nutrients some foods do not list; their totals add up only the foods that do. */
  incomplete_nutrients: ('sugar_g' | 'sodium_mg' | 'calcium_mg' | 'iron_mg')[]
  total_cost_inr: number | null
  unpriced_food_ids: number[]
}

// --- Diet plans (backend/app/schemas/diet.py) ---------------------------------------------

export type MealType = 'breakfast' | 'mid_morning_snack' | 'lunch' | 'evening_snack' | 'dinner'
export type PlanStatus = 'draft' | 'saved'

export interface PlanNutrients {
  kcal: number
  protein_g: number
  carbs_g: number
  fat_g: number
  fibre_g: number
}

/** What a plan was generated for; profile edits later do not change it. */
export interface PlanTargets extends PlanNutrients {
  daily_budget_inr: number
  diet_preference: DietPreference
  fitness_goal: FitnessGoal
}

export interface PlanItem {
  id: number
  food: FoodSummary
  quantity_g: number
  nutrients: PlanNutrients
  /** Estimated; null when the food has no price. */
  cost_inr: number | null
  cost_per_100g_inr: number | null
  warnings: string[]
}

export interface PlanMeal {
  id: number
  meal_type: MealType
  name: string
  template_key: string | null
  target_kcal: number
  items: PlanItem[]
  totals: PlanNutrients
  cost_inr: number
}

export interface PlanWarning {
  code: string
  severity: 'info' | 'caution'
  message: string
}

export interface DietPlan {
  id: number
  name: string
  status: PlanStatus
  is_active: boolean
  created_at: string
  updated_at: string
  generation_seed: number | null
  targets: PlanTargets
  meals: PlanMeal[]
  totals: PlanNutrients
  cost: {
    is_estimate: true
    total_inr: number
    daily_budget_inr: number
    basis: string
    unpriced_food_ids: number[]
  }
  warnings: PlanWarning[]
  targets_outdated: boolean
}

export interface DietPlanSummary {
  id: number
  name: string
  status: PlanStatus
  is_active: boolean
  created_at: string
  meal_count: number
  totals: PlanNutrients
  cost_inr: number
  targets: PlanTargets
}

export interface DietPlanPage {
  items: DietPlanSummary[]
  total: number
  limit: number
  offset: number
}

/** PUT /diet/{id}: the whole plan as the user wants it. */
export interface DietPlanUpdate {
  name: string
  status: PlanStatus
  is_active: boolean
  meals: { meal_type: MealType; items: { food_id: number; quantity_g: number }[] }[]
}

// --- Budget: replacing meals and foods, value for money, your prices --------------------

/** How an option differs from what the plan has now (positive means more). */
export interface PlanChange {
  kcal: number
  protein_g: number
  cost_inr: number | null
}

export interface OptionItem {
  food: FoodSummary
  quantity_g: number
  nutrients: PlanNutrients
  cost_inr: number | null
}

export interface MealOption {
  template_key: string | null
  name: string
  items: OptionItem[]
  totals: PlanNutrients
  cost_inr: number
  change: PlanChange
}

/** GET /diet/{id}/meals/{meal_type}/options */
export interface MealOptions {
  meal_type: MealType
  target_kcal: number
  current: MealOption
  options: MealOption[]
}

export interface FoodAlternative extends OptionItem {
  change: PlanChange
}

/** GET /diet/{id}/items/{item_id}/alternatives */
export interface FoodAlternatives {
  item_id: number
  /** What the substitutes keep: the protein, the energy or the weight. */
  match_by: 'protein' | 'kcal' | 'weight'
  current: FoodAlternative
  alternatives: FoodAlternative[]
}

export type ValueMetric = 'protein' | 'kcal'

/** GET /foods/value */
export interface FoodValuePage {
  metric: ValueMetric
  items: {
    food: FoodSummary
    cost_per_100g_inr: number
    per_rupee: number
    is_your_price: boolean
  }[]
  note: string
}

/** A price you set for a system food (GET /prices, PUT /prices/{food_id}). */
export interface UserPrice {
  food: FoodSummary
  price_inr: number
  price_quantity_g: number
  per_100g_inr: number
  /** FitPlanner's estimate, for comparison. */
  default: {
    price_inr: number
    price_quantity_g: number
    price_unit_label: string | null
    per_100g_inr: number
  } | null
  updated_at: string
}

// --- Food diary (backend/app/schemas/diary.py) -------------------------------------------

/** A calendar date, "2026-12-25": the user's local date, never converted to UTC. */
export type LocalDate = string

export interface DiaryEntry {
  id: number
  entry_date: LocalDate
  meal_type: MealType
  food: FoodSummary
  quantity_g: number
  /** Worked out from the food's values when the entry was saved. */
  nutrients: PlanNutrients
  warnings: string[]
  created_at: string
  updated_at: string
}

/** Current targets from the body analysis; past days are compared with them too. */
export type DiaryTargets = PlanNutrients

export interface DiaryMeal {
  meal_type: MealType
  totals: PlanNutrients
  entries: DiaryEntry[]
}

/** GET /diary?date= */
export interface DiaryDay {
  date: LocalDate
  targets: DiaryTargets | null
  totals: PlanNutrients
  /** Negative when over the target. */
  remaining_kcal: number | null
  meals: DiaryMeal[]
  entry_count: number
}

export interface DiaryEntryCreate {
  entry_date: LocalDate
  meal_type: MealType
  food_id: number
  quantity_g: number
}

export interface DiaryEntryUpdate {
  meal_type: MealType
  quantity_g: number
}

/** POST /diary/copy-plan */
export interface CopyPlanResult {
  added: number
  day: DiaryDay
}

export interface DiaryDayTotal {
  date: LocalDate
  totals: PlanNutrients
  entry_count: number
}

/** GET /diary/summary?start=&end= (at most 92 days) */
export interface DiarySummary {
  start: LocalDate
  end: LocalDate
  targets: DiaryTargets | null
  days: DiaryDayTotal[]
  logged_days: number
  averages: PlanNutrients | null
}

// --- Progress (backend/app/schemas/progress.py) ------------------------------------------

export interface ProgressInput {
  recorded_on: LocalDate
  weight_kg: number
  waist_cm: number | null
  chest_cm: number | null
  arm_cm: number | null
  hip_cm: number | null
  body_fat_pct: number | null
  notes: string | null
}

export interface ProgressRecord extends ProgressInput {
  id: number
  created_at: string
  updated_at: string
}

/** POST /progress and PUT /progress/{id}. */
export interface SavedProgressRecord extends ProgressRecord {
  /** The newest check-in changed the profile's weight or body fat, and so the targets. */
  profile_updated: boolean
}

/** GET /progress/history: oldest first. */
export interface ProgressHistory {
  items: ProgressRecord[]
  total: number
}

export interface GoalProgress {
  direction: 'lose' | 'gain' | 'maintain'
  start_date: LocalDate
  start_weight_kg: number
  current_date: LocalDate
  current_weight_kg: number
  target_weight_kg: number
  change_kg: number
  /** Target minus current; 0 once reached. */
  remaining_kg: number
  /** Null when the goal is to keep the weight. */
  completion_pct: number | null
  reached: boolean
}

export interface PeriodSummary {
  start: LocalDate
  /** Today for the current period. */
  end: LocalDate
  check_ins: number
  average_weight_kg: number | null
  /** The period's last check-in minus the last one before the period. */
  weight_change_kg: number | null
  logged_days: number
  average_kcal: number | null
  average_protein_g: number | null
}

/** GET /progress/summary?today= */
export interface ProgressSummary {
  goal: GoalProgress | null
  target_kcal: number | null
  /** Newest first; weeks start on Monday. */
  weeks: PeriodSummary[]
  months: PeriodSummary[]
}

// --- Workouts (backend/app/schemas/workout.py) -------------------------------------------

export type SplitType = 'full_body' | 'upper_lower' | 'push_pull_legs' | 'beginner'
export type Equipment =
  | 'bodyweight'
  | 'dumbbell'
  | 'barbell'
  | 'bench'
  | 'machine'
  | 'cable'
  | 'resistance_band'
  | 'kettlebell'
  | 'pull_up_bar'
export type MuscleGroup =
  | 'chest'
  | 'back'
  | 'shoulders'
  | 'biceps'
  | 'triceps'
  | 'forearms'
  | 'quadriceps'
  | 'hamstrings'
  | 'glutes'
  | 'calves'
  | 'core'
  | 'full_body'
export type MovementPattern =
  | 'horizontal_push'
  | 'vertical_push'
  | 'horizontal_pull'
  | 'vertical_pull'
  | 'squat'
  | 'hinge'
  | 'lunge'
  | 'isolation'
  | 'core'
  | 'cardio'

export interface Exercise {
  id: number
  slug: string
  name: string
  primary_muscle: MuscleGroup
  secondary_muscles: string | null
  /** The main piece, for grouping. */
  equipment: Equipment
  /** Everything it needs; empty for bodyweight. */
  needs: Equipment[]
  movement_pattern: MovementPattern
  difficulty: ExperienceLevel
  is_compound: boolean
  /** Held for a time: the plan's reps are seconds. */
  is_timed: boolean
  /** Reps are for each side. */
  is_unilateral: boolean
  steps: string[]
  tips: string | null
}

export interface ExerciseList {
  items: Exercise[]
  total: number
}

export interface ExerciseFilters {
  muscle?: MuscleGroup
  equipment?: Equipment[]
  difficulty?: ExperienceLevel
  q?: string
}

/** POST /workouts/generate */
export interface GenerateWorkoutRequest {
  split: SplitType | 'recommended'
  days_per_week: number
  session_duration_min: number
  equipment: Equipment[]
}

export interface PlannedExercise {
  id: number
  position: number
  exercise: Exercise
  sets: number
  reps_min: number
  reps_max: number
  unit: 'reps' | 'seconds'
  rest_seconds: number
  notes: string | null
}

export interface WorkoutDay {
  id: number
  day_number: number
  title: string
  focus: string
  /** 0 is Monday. */
  suggested_weekday: number
  estimated_minutes: number
  exercises: PlannedExercise[]
}

/** GET /workouts */
export interface WorkoutPlan {
  id: number
  name: string
  split_type: SplitType
  fitness_goal: FitnessGoal
  experience: ExperienceLevel
  days_per_week: number
  session_duration_min: number
  equipment: Equipment[]
  /** What the plan could not include, and why. */
  notes: string[]
  /** Safety notes; the first says it is not medical advice. */
  cautions: string[]
  profile_changed: boolean
  created_at: string
  days: WorkoutDay[]
}

export interface WorkoutSession {
  id: number
  workout_plan_id: number | null
  plan_day_id: number | null
  session_date: LocalDate
  title: string
  duration_min: number | null
  notes: string | null
  completed_at: string
}

export interface WorkoutSessionList {
  items: WorkoutSession[]
  total: number
}

// --- Grocery (backend/app/schemas/grocery.py) --------------------------------------------

export type GroceryUnit = 'g' | 'kg' | 'ml' | 'l' | 'piece' | 'pack'

export interface GroceryItem {
  id: number
  name: string
  /** Null for items the user typed in. */
  food_id: number | null
  category: { slug: string; name: string } | null
  quantity: number
  unit: GroceryUnit
  /** Units this item's quantity can be given in. */
  units: GroceryUnit[]
  estimated_cost_inr: number | null
  is_purchased: boolean
  is_custom: boolean
}

export interface GroceryTotals {
  is_estimate: true
  estimated_total_inr: number
  purchased_inr: number
  to_buy_inr: number
  /** Negative when over the budget. */
  remaining_budget_inr: number
  unpriced_items: number
}

/** GET /grocery, and every change to a list. */
export interface GroceryList {
  id: number
  name: string
  week_start: LocalDate
  week_end: LocalDate
  days: number
  diet_plan_id: number | null
  diet_plan_name: string | null
  weekly_budget_inr: number
  totals: GroceryTotals
  cost_basis: string
  items: GroceryItem[]
  created_at: string
  updated_at: string
}

export interface GroceryItemUpdate {
  quantity: number
  unit: GroceryUnit
  is_purchased: boolean
  name?: string | null
  category_slug?: string | null
  estimated_cost_inr?: number | null
}

export interface CustomGroceryItem {
  list_id: number
  name: string
  quantity: number
  unit: GroceryUnit
  category_slug?: string | null
  estimated_cost_inr?: number | null
}

// --- AI assistant (backend/app/schemas/assistant.py) -------------------------------------

export interface AssistantLimits {
  hourly_limit: number
  hourly_remaining: number
  daily_limit: number
  daily_remaining: number
}

/** GET /assistant/status */
export interface AssistantStatus {
  /** False until the server has an AI_API_KEY. */
  configured: boolean
  model: string | null
  limits: AssistantLimits
  max_message_chars: number
  disclaimer: string
}

export interface AssistantMessage {
  id: number
  role: 'user' | 'assistant'
  content: string
  created_at: string
}

/** A database food the reply names, with its real values. */
export interface MentionedFood {
  id: number
  name: string
  serving: string
  per_serving: PlanNutrients
  cost_per_serving_inr: number | null
  fits_you: boolean | null
}

/** POST /assistant/chat */
export interface AssistantReply {
  message: AssistantMessage
  reply: AssistantMessage
  foods: MentionedFood[]
  /** What the assistant was told about the user. */
  used: string[]
  limits: AssistantLimits
}
