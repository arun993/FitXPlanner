import { api } from '@/services/api'
import type {
  LocalDate,
  ProgressHistory,
  ProgressInput,
  ProgressSummary,
  SavedProgressRecord,
} from '@/types/api'

export function getProgressHistory(signal?: AbortSignal): Promise<ProgressHistory> {
  return api.get<ProgressHistory>('/progress/history', { signal })
}

export function getProgressSummary(
  today: LocalDate,
  signal?: AbortSignal,
): Promise<ProgressSummary> {
  return api.get<ProgressSummary>('/progress/summary', { query: { today }, signal })
}

export function addCheckIn(body: ProgressInput): Promise<SavedProgressRecord> {
  return api.post<SavedProgressRecord>('/progress', body)
}

export function updateCheckIn(id: number, body: ProgressInput): Promise<SavedProgressRecord> {
  return api.put<SavedProgressRecord>(`/progress/${id}`, body)
}

export function deleteCheckIn(id: number): Promise<void> {
  return api.delete(`/progress/${id}`)
}
