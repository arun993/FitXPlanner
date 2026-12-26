import { api } from '@/services/api'
import type {
  Exercise,
  ExerciseFilters,
  ExerciseList,
  GenerateWorkoutRequest,
  LocalDate,
  WorkoutPlan,
  WorkoutSession,
  WorkoutSessionList,
} from '@/types/api'

/** The plan the user follows; 404 when there is none. */
export function getWorkoutPlan(signal?: AbortSignal): Promise<WorkoutPlan> {
  return api.get<WorkoutPlan>('/workouts', { signal })
}

/** A new plan; it replaces the current one (completed workouts stay). */
export function generateWorkoutPlan(body: GenerateWorkoutRequest): Promise<WorkoutPlan> {
  return api.post<WorkoutPlan>('/workouts/generate', body)
}

export function completeWorkout(
  planDayId: number,
  sessionDate: LocalDate,
  extra: { duration_min?: number; notes?: string } = {},
): Promise<WorkoutSession> {
  return api.post<WorkoutSession>('/workouts/complete', {
    plan_day_id: planDayId,
    session_date: sessionDate,
    ...extra,
  })
}

export function getWorkoutSessions(
  start: LocalDate,
  end: LocalDate,
  signal?: AbortSignal,
): Promise<WorkoutSessionList> {
  return api.get<WorkoutSessionList>('/workouts/sessions', { query: { start, end }, signal })
}

export function deleteWorkoutSession(id: number): Promise<void> {
  return api.delete(`/workouts/sessions/${id}`)
}

export function listExercises(
  filters: ExerciseFilters = {},
  signal?: AbortSignal,
): Promise<ExerciseList> {
  const params = new URLSearchParams()
  if (filters.muscle) params.set('muscle', filters.muscle)
  if (filters.difficulty) params.set('difficulty', filters.difficulty)
  if (filters.q?.trim()) params.set('q', filters.q.trim())
  for (const piece of filters.equipment ?? []) params.append('equipment', piece)
  const search = params.toString()
  return api.get<ExerciseList>(`/workouts/exercises${search ? `?${search}` : ''}`, { signal })
}

export function getExercise(id: number, signal?: AbortSignal): Promise<Exercise> {
  return api.get<Exercise>(`/workouts/exercises/${id}`, { signal })
}
