import { useQuery } from '@tanstack/react-query'

import { BODY_ANALYSIS_QUERY_KEY } from '@/lib/queryKeys'
import { getMyBodyAnalysis } from '@/services/body-analysis'

/** The dashboard and the body analysis page share this query (and its cache). */
export function useBodyAnalysis() {
  return useQuery({
    queryKey: BODY_ANALYSIS_QUERY_KEY,
    queryFn: ({ signal }) => getMyBodyAnalysis(signal),
  })
}
