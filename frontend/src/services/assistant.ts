import { api } from '@/services/api'
import type { AssistantMessage, AssistantReply, AssistantStatus, LocalDate } from '@/types/api'

export function getAssistantStatus(signal?: AbortSignal): Promise<AssistantStatus> {
  return api.get<AssistantStatus>('/assistant/status', { signal })
}

export function getAssistantHistory(signal?: AbortSignal): Promise<AssistantMessage[]> {
  return api
    .get<{ items: AssistantMessage[] }>('/assistant/history', { query: { limit: 100 }, signal })
    .then((page) => page.items)
}

/** `today` is the user's local date, so the answer can use today's diary. */
export function askAssistant(message: string, today: LocalDate): Promise<AssistantReply> {
  return api.post<AssistantReply>('/assistant/chat', { message, today })
}

export function clearAssistantHistory(): Promise<void> {
  return api.delete('/assistant/history')
}
