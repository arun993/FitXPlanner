import { useQueryClient } from '@tanstack/react-query'
import { useCallback } from 'react'

import { DIARY_QUERY_KEY, PROGRESS_QUERY_KEY } from '@/lib/queryKeys'

/** After a diary change: every diary day and range, and the progress summaries (which
 * average the diary's intake). */
export function useDiaryRefresh(): () => Promise<void> {
  const queryClient = useQueryClient()
  return useCallback(async () => {
    await Promise.all(
      [DIARY_QUERY_KEY, PROGRESS_QUERY_KEY].map((queryKey) =>
        queryClient.invalidateQueries({ queryKey }),
      ),
    )
  }, [queryClient])
}
