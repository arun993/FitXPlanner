import { addDays, daysBetween, fromLocalDate, todayLocal } from '@/lib/dates'
import type {
  Equipment,
  ExperienceLevel,
  GenerateWorkoutRequest,
  LocalDate,
  MuscleGroup,
  PlannedExercise,
  SplitType,
  WorkoutPlan,
} from '@/types/api'

export const SPLIT_OPTIONS: {
  value: SplitType | 'recommended'
  label: string
  description: string
  /** Days a week the split works with (the API's ALLOWED_DAYS). */
  days: readonly number[]
}[] = [
  {
    value: 'recommended',
    label: 'Recommended',
    description: 'Chosen for your days and experience',
    days: [1, 2, 3, 4, 5, 6],
  },
  {
    value: 'beginner',
    label: 'Beginner full body',
    description: 'Simple whole-body sessions, 1 to 4 days',
    days: [1, 2, 3, 4],
  },
  {
    value: 'full_body',
    label: 'Full body',
    description: 'Every muscle each session, 1 to 4 days',
    days: [1, 2, 3, 4],
  },
  {
    value: 'upper_lower',
    label: 'Upper/Lower',
    description: 'Upper and lower body on alternate days, 2 to 6 days',
    days: [2, 3, 4, 5, 6],
  },
  {
    value: 'push_pull_legs',
    label: 'Push/Pull/Legs',
    description: 'Pushing, pulling and leg days, 3, 5 or 6 days',
    days: [3, 5, 6],
  },
]

export const SPLIT_LABELS: Record<SplitType, string> = {
  beginner: 'Beginner full body',
  full_body: 'Full body',
  upper_lower: 'Upper/Lower',
  push_pull_legs: 'Push/Pull/Legs',
}

/** Equipment the user can choose; bodyweight exercises are always included. */
export const EQUIPMENT_OPTIONS: { value: Exclude<Equipment, 'bodyweight'>; label: string }[] = [
  { value: 'dumbbell', label: 'Dumbbells' },
  { value: 'barbell', label: 'Barbell' },
  { value: 'bench', label: 'Bench' },
  { value: 'kettlebell', label: 'Kettlebell' },
  { value: 'resistance_band', label: 'Resistance band' },
  { value: 'pull_up_bar', label: 'Pull-up bar' },
  { value: 'machine', label: 'Gym machines' },
  { value: 'cable', label: 'Cable machine' },
]

export const EQUIPMENT_LABELS: Record<Equipment, string> = {
  bodyweight: 'No equipment',
  ...Object.fromEntries(EQUIPMENT_OPTIONS.map((option) => [option.value, option.label])),
} as Record<Equipment, string>

export const EQUIPMENT_PRESETS: { label: string; equipment: Equipment[] }[] = [
  { label: 'Home, no equipment', equipment: [] },
  { label: 'Home with dumbbells', equipment: ['dumbbell'] },
  { label: 'Home with bands and a bar', equipment: ['resistance_band', 'pull_up_bar'] },
  { label: 'Full gym', equipment: EQUIPMENT_OPTIONS.map((option) => option.value) },
]

export const MUSCLE_LABELS: Record<MuscleGroup, string> = {
  chest: 'Chest',
  back: 'Back',
  shoulders: 'Shoulders',
  biceps: 'Biceps',
  triceps: 'Triceps',
  forearms: 'Forearms',
  quadriceps: 'Quads',
  hamstrings: 'Hamstrings',
  glutes: 'Glutes',
  calves: 'Calves',
  core: 'Core',
  full_body: 'Conditioning',
}

export const DIFFICULTY_LABELS: Record<ExperienceLevel, string> = {
  beginner: 'Beginner',
  intermediate: 'Intermediate',
  advanced: 'Advanced',
}

export const SESSION_LENGTHS = [20, 30, 45, 60, 75, 90] as const
export const DAY_CHOICES = [1, 2, 3, 4, 5, 6] as const

const WEEKDAY_NAMES = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

export function weekdayName(index: number): string {
  return WEEKDAY_NAMES[index] ?? ''
}

/** "3 × 8–12", "2 × 20–30 s" */
export function setsAndReps(
  item: Pick<PlannedExercise, 'sets' | 'reps_min' | 'reps_max' | 'unit'>,
) {
  const reps =
    item.reps_min === item.reps_max ? `${item.reps_min}` : `${item.reps_min}–${item.reps_max}`
  return `${item.sets} × ${reps}${item.unit === 'seconds' ? ' s' : ''}`
}

/** "90 s", "2 min", "2 min 30 s" */
export function restText(seconds: number): string {
  if (seconds < 120) return `${seconds} s`
  const minutes = Math.floor(seconds / 60)
  const rest = seconds % 60
  return rest ? `${minutes} min ${rest} s` : `${minutes} min`
}

/** Monday of the week that holds `date` (weeks start on Monday, as in the API). */
export function weekStart(date: LocalDate = todayLocal()): LocalDate {
  const weekday = (fromLocalDate(date).getDay() + 6) % 7
  return addDays(date, -weekday)
}

/** The date of a plan day's suggested weekday in the week of `today`. */
export function suggestedDate(weekday: number, today: LocalDate = todayLocal()): LocalDate {
  return addDays(weekStart(today), weekday)
}

/** "Today", "Tomorrow", "Yesterday" or the weekday's name. */
export function relativeDay(date: LocalDate, today: LocalDate = todayLocal()): string {
  const offset = daysBetween(today, date)
  if (offset === 0) return 'Today'
  if (offset === 1) return 'Tomorrow'
  if (offset === -1) return 'Yesterday'
  return weekdayName((fromLocalDate(date).getDay() + 6) % 7)
}

/** Form values for the generator: the plan's settings, else the profile's days. */
export function generatorDefaults(
  plan: WorkoutPlan | undefined,
  profileDays: number | undefined,
): GenerateWorkoutRequest {
  if (plan) {
    return {
      split: 'recommended',
      days_per_week: plan.days_per_week,
      session_duration_min: plan.session_duration_min,
      equipment: plan.equipment,
    }
  }
  const days = profileDays && profileDays >= 1 ? Math.min(profileDays, 6) : 3
  return { split: 'recommended', days_per_week: days, session_duration_min: 45, equipment: [] }
}

export function splitAllows(split: SplitType | 'recommended', days: number): boolean {
  return SPLIT_OPTIONS.find((option) => option.value === split)?.days.includes(days) ?? false
}
