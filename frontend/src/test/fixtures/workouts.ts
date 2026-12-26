import type {
  Exercise,
  PlannedExercise,
  WorkoutDay,
  WorkoutPlan,
  WorkoutSession,
} from '@/types/api'

// Shapes match backend/app/schemas/workout.py; exercises as the seeded library has them.

function exercise(id: number, name: string, changes: Partial<Exercise> = {}): Exercise {
  return {
    id,
    slug: name.toLowerCase().replace(/[^a-z]+/g, '-'),
    name,
    primary_muscle: 'quadriceps',
    secondary_muscles: 'glutes',
    equipment: 'bodyweight',
    needs: [],
    movement_pattern: 'squat',
    difficulty: 'beginner',
    is_compound: true,
    is_timed: false,
    is_unilateral: false,
    steps: ['Stand with your feet shoulder-width apart.', 'Sit down as low as is comfortable.'],
    tips: 'Keep your chest up.',
    ...changes,
  }
}

export const SQUAT = exercise(1, 'Bodyweight squat')
export const PUSH_UP = exercise(2, 'Incline push-up', {
  primary_muscle: 'chest',
  movement_pattern: 'horizontal_push',
  steps: ['Place your hands on a sturdy raised surface.', 'Lower your chest, then push back up.'],
  tips: 'The higher the surface, the easier the push-up.',
})
export const ROW = exercise(3, 'One-arm dumbbell row', {
  primary_muscle: 'back',
  equipment: 'dumbbell',
  needs: ['dumbbell'],
  movement_pattern: 'horizontal_pull',
  is_unilateral: true,
})
export const PLANK = exercise(4, 'Plank', {
  primary_muscle: 'core',
  movement_pattern: 'core',
  is_compound: false,
  is_timed: true,
})
export const BENCH = exercise(5, 'Dumbbell bench press', {
  primary_muscle: 'chest',
  equipment: 'dumbbell',
  needs: ['bench', 'dumbbell'],
  movement_pattern: 'horizontal_push',
})
export const LIBRARY = [BENCH, SQUAT, PUSH_UP, ROW, PLANK]

let nextId = 100

function planned(item: Exercise, sets: number, reps: [number, number], rest: number) {
  return {
    id: (nextId += 1),
    position: 0,
    exercise: item,
    sets,
    reps_min: reps[0],
    reps_max: reps[1],
    unit: item.is_timed ? 'seconds' : 'reps',
    rest_seconds: rest,
    notes: item.is_unilateral ? 'Reps are for each side.' : null,
  } satisfies PlannedExercise
}

function day(id: number, number: number, title: string, weekday: number): WorkoutDay {
  return {
    id,
    day_number: number,
    title,
    focus: 'full_body',
    suggested_weekday: weekday,
    estimated_minutes: 38,
    exercises: [
      planned(SQUAT, 3, [8, 12], 90),
      planned(PUSH_UP, 3, [8, 12], 90),
      planned(ROW, 3, [8, 12], 90),
      planned(PLANK, 2, [20, 30], 45),
    ],
  }
}

export function samplePlan(changes: Partial<WorkoutPlan> = {}): WorkoutPlan {
  return {
    id: 7,
    name: 'Beginner full body, 3 days a week',
    split_type: 'beginner',
    fitness_goal: 'weight_gain',
    experience: 'beginner',
    days_per_week: 3,
    session_duration_min: 45,
    equipment: ['dumbbell'],
    notes: [],
    cautions: [
      'This is a general training plan, not medical or rehabilitation advice. Warm up first, use a weight you can control with good form, and stop any exercise that hurts.',
    ],
    profile_changed: false,
    created_at: '2026-12-21T08:00:00Z',
    days: [
      day(71, 1, 'Beginner full body A: quads, chest, back, core', 0),
      day(72, 2, 'Beginner full body B: quads, chest, back, core', 2),
      day(73, 3, 'Beginner full body C: quads, chest, back, core', 4),
    ],
    ...changes,
  }
}

export function sessionOf(dayId: number, date: string, title: string): WorkoutSession {
  return {
    id: (nextId += 1),
    workout_plan_id: 7,
    plan_day_id: dayId,
    session_date: date,
    title,
    duration_min: null,
    notes: null,
    completed_at: `${date}T18:00:00Z`,
  }
}
