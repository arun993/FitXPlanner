import { api } from '@/services/api'
import type { BodyAnalysis } from '@/types/api'

/** Targets and explanations for the signed-in user's saved profile. */
export function getMyBodyAnalysis(signal?: AbortSignal): Promise<BodyAnalysis> {
  return api.get<BodyAnalysis>('/calculator/body-analysis', { signal })
}
