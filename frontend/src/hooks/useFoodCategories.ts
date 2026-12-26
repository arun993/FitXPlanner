import { useQuery } from '@tanstack/react-query'

import { FOOD_CATEGORIES_QUERY_KEY } from '@/lib/queryKeys'
import { getFoodCategories } from '@/services/foods'

/** The food categories (they change only with a new food catalog). */
export function useFoodCategories() {
  return useQuery({
    queryKey: FOOD_CATEGORIES_QUERY_KEY,
    queryFn: ({ signal }) => getFoodCategories(signal),
    staleTime: Infinity,
  })
}
