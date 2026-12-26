import { api } from '@/services/api'
import type {
  CopyPlanResult,
  DiaryDay,
  DiaryEntry,
  DiaryEntryCreate,
  DiaryEntryUpdate,
  DiarySummary,
  LocalDate,
  MealType,
} from '@/types/api'

export function getDiaryDay(date: LocalDate, signal?: AbortSignal): Promise<DiaryDay> {
  return api.get<DiaryDay>('/diary', { query: { date }, signal })
}

/** Daily totals from `start` to `end` (at most 92 days), every day included. */
export function getDiarySummary(
  start: LocalDate,
  end: LocalDate,
  signal?: AbortSignal,
): Promise<DiarySummary> {
  return api.get<DiarySummary>('/diary/summary', { query: { start, end }, signal })
}

export function addDiaryEntry(body: DiaryEntryCreate): Promise<DiaryEntry> {
  return api.post<DiaryEntry>('/diary', body)
}

export function updateDiaryEntry(id: number, body: DiaryEntryUpdate): Promise<DiaryEntry> {
  return api.put<DiaryEntry>(`/diary/${id}`, body)
}

export function deleteDiaryEntry(id: number): Promise<void> {
  return api.delete(`/diary/${id}`)
}

/** Log one meal, or every meal, of the saved plan the user follows. */
export function copyPlanToDiary(date: LocalDate, mealType?: MealType): Promise<CopyPlanResult> {
  return api.post<CopyPlanResult>('/diary/copy-plan', {
    entry_date: date,
    ...(mealType ? { meal_type: mealType } : {}),
  })
}
