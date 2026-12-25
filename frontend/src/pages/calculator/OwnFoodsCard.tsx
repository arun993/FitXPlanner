import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ChefHat, Pencil, Plus, Trash2, Wheat } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router'

import { Alert } from '@/components/ui/Alert'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { buttonVariants } from '@/components/ui/button-variants'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { EmptyState } from '@/components/ui/EmptyState'
import { Modal } from '@/components/ui/Modal'
import { Skeleton } from '@/components/ui/Skeleton'
import { useToast } from '@/hooks/useToast'
import { editPath, OWN_FOODS_PARAMS } from '@/lib/foods'
import { formatNumber } from '@/lib/format'
import { FOOD_CALCULATION_QUERY_KEY, FOODS_QUERY_KEY, PROFILE_QUERY_KEY } from '@/lib/queryKeys'
import { deleteOwnFood, searchFoods } from '@/services/foods'
import type { FoodSummary } from '@/types/api'

interface OwnFoodsCardProps {
  onAdd: (food: FoodSummary) => void
  onDeleted: (foodId: number) => void
}

/** Your custom foods and recipes, with add, edit and delete. */
export function OwnFoodsCard({ onAdd, onDeleted }: OwnFoodsCardProps) {
  const queryClient = useQueryClient()
  const toast = useToast()
  const [deleting, setDeleting] = useState<FoodSummary | null>(null)
  const foods = useQuery({
    queryKey: [...FOODS_QUERY_KEY, 'search', OWN_FOODS_PARAMS],
    queryFn: ({ signal }) => searchFoods(OWN_FOODS_PARAMS, signal),
  })
  const remove = useMutation({
    mutationFn: (food: FoodSummary) =>
      deleteOwnFood({ id: food.id, kind: food.kind === 'recipe' ? 'recipe' : 'custom' }),
    onSuccess: (_, food) => {
      setDeleting(null)
      onDeleted(food.id)
      toast.success(`${food.name} deleted`)
      void queryClient.invalidateQueries({ queryKey: FOODS_QUERY_KEY })
      // Mark old results stale without refetching: the on-screen calculation still names
      // the deleted food until the list update reaches it, and would fail with 422.
      void queryClient.invalidateQueries({
        queryKey: FOOD_CALCULATION_QUERY_KEY,
        refetchType: 'none',
      })
      // Deleting a food also removes it from your likes and dislikes.
      void queryClient.invalidateQueries({ queryKey: PROFILE_QUERY_KEY })
    },
  })

  const items = foods.data?.items ?? []

  return (
    <Card>
      <CardHeader
        title="Your foods and recipes"
        description="Foods you add from a label, and dishes computed from their ingredients."
        action={
          <>
            <Link
              to="/calculator/foods/new"
              className={buttonVariants({ variant: 'outline', size: 'sm' })}
            >
              <Wheat className="size-3.5" aria-hidden />
              Add a food
            </Link>
            <Link
              to="/calculator/recipes/new"
              className={buttonVariants({ variant: 'outline', size: 'sm' })}
            >
              <ChefHat className="size-3.5" aria-hidden />
              Create a recipe
            </Link>
          </>
        }
        className="flex-col sm:flex-row"
      />
      <CardContent>
        {foods.isPending && <Skeleton className="h-16 w-full" />}
        {foods.isError && <Alert tone="danger">{foods.error.message}</Alert>}
        {foods.data && items.length === 0 && (
          <EmptyState
            as="h3"
            icon={ChefHat}
            title="Nothing here yet"
            description="Add a packaged food from its label, or build a recipe from foods in the database. They work like every other food in the calculator."
            className="py-6"
          />
        )}
        {items.length > 0 && (
          <ul className="divide-y divide-border">
            {items.map((food) => (
              <li key={food.id} className="flex flex-wrap items-center gap-x-3 gap-y-2 py-3">
                <div className="min-w-0 flex-1">
                  <p className="flex items-center gap-2 font-medium">
                    <span className="truncate">{food.name}</span>
                    <Badge>{food.kind === 'recipe' ? 'Recipe' : 'Custom food'}</Badge>
                  </p>
                  <p className="text-xs text-muted">
                    {formatNumber(food.per_100g.kcal, 0)} kcal ·{' '}
                    {formatNumber(food.per_100g.protein_g)} g protein per 100 g
                  </p>
                </div>
                <div className="flex gap-1">
                  <Button
                    variant="secondary"
                    size="sm"
                    icon={Plus}
                    onClick={() => onAdd(food)}
                    aria-label={`Add ${food.name} to the calculator`}
                  >
                    Add
                  </Button>
                  <Link
                    to={editPath(food)}
                    className={buttonVariants({ variant: 'ghost', size: 'icon-sm' })}
                    aria-label={`Edit ${food.name}`}
                  >
                    <Pencil className="size-3.5" aria-hidden />
                  </Link>
                  <Button
                    variant="ghost"
                    size="icon-sm"
                    icon={Trash2}
                    aria-label={`Delete ${food.name}`}
                    onClick={() => {
                      remove.reset()
                      setDeleting(food)
                    }}
                  />
                </div>
              </li>
            ))}
          </ul>
        )}
      </CardContent>

      <Modal
        open={deleting !== null}
        onClose={() => setDeleting(null)}
        title={`Delete ${deleting?.name ?? 'this food'}?`}
        description="It disappears from search and from your liked and disliked foods."
        size="sm"
        footer={
          <>
            <Button variant="ghost" onClick={() => setDeleting(null)}>
              Cancel
            </Button>
            <Button
              variant="danger"
              icon={Trash2}
              loading={remove.isPending}
              onClick={() => deleting && remove.mutate(deleting)}
            >
              Delete
            </Button>
          </>
        }
      >
        {remove.isError ? (
          <Alert tone="danger">{remove.error.message}</Alert>
        ) : (
          <p className="text-sm text-muted">This cannot be undone.</p>
        )}
      </Modal>
    </Card>
  )
}
