import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ChevronLeft, ChevronRight, RefreshCw, ShoppingBasket } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router'

import { AddItemForm } from '@/components/grocery/AddItemForm'
import { GroceryItemRow } from '@/components/grocery/GroceryItemRow'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { buttonVariants } from '@/components/ui/button-variants'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { Checkbox } from '@/components/ui/Checkbox'
import { EmptyState } from '@/components/ui/EmptyState'
import { Modal } from '@/components/ui/Modal'
import { PageHeader } from '@/components/ui/PageHeader'
import { ProgressBar } from '@/components/ui/ProgressBar'
import { Select } from '@/components/ui/Select'
import { Skeleton } from '@/components/ui/Skeleton'
import { useToast } from '@/hooks/useToast'
import { addDays, daysBetween, shortDay, todayLocal } from '@/lib/dates'
import { formatRupees } from '@/lib/format'
import { groupByCategory } from '@/lib/grocery'
import { GROCERY_QUERY_KEY, PLAN_HISTORY_QUERY_KEY } from '@/lib/queryKeys'
import { weekStart } from '@/lib/workouts'
import { ApiError } from '@/services/api'
import { getPlanHistory } from '@/services/diet'
import {
  addGroceryItem,
  deleteGroceryItem,
  generateGroceryList,
  getGroceryList,
  updateGroceryItem,
} from '@/services/grocery'
import type {
  CustomGroceryItem,
  DietPlanSummary,
  GroceryItem,
  GroceryItemUpdate,
  GroceryList,
  LocalDate,
} from '@/types/api'

/** "this week", "next week", "last week" or "the week of 7 Dec". */
/** What a row can change: bought or not, quantity and unit. */
type RowChange = Partial<Pick<GroceryItemUpdate, 'quantity' | 'unit' | 'is_purchased'>>

function weekName(week: LocalDate, thisWeek: LocalDate): string {
  const offset = daysBetween(thisWeek, week) / 7
  if (offset === 0) return 'this week'
  if (offset === 1) return 'next week'
  if (offset === -1) return 'last week'
  return `the week of ${shortDay(week)}`
}

function weekLabel(week: LocalDate, thisWeek: LocalDate): string {
  const range = `${shortDay(week)} – ${shortDay(addDays(week, 6))}`
  const name = weekName(week, thisWeek)
  return name.startsWith('the week') ? range : `${name[0].toUpperCase()}${name.slice(1)} · ${range}`
}

function Totals({ list }: { list: GroceryList }) {
  const { totals } = list
  const over = totals.remaining_budget_inr < 0
  return (
    <Card>
      <CardHeader title="Estimated cost" description="Against your weekly food budget." />
      <CardContent className="space-y-4">
        <ProgressBar
          label="Estimated total"
          value={totals.estimated_total_inr}
          max={list.weekly_budget_inr}
          tone={over ? 'danger' : 'brand'}
          valueLabel={`${formatRupees(totals.estimated_total_inr)} of ${formatRupees(list.weekly_budget_inr)}`}
        />
        <dl className="grid grid-cols-3 gap-3 text-center">
          <div className="rounded-xl bg-surface-muted px-2 py-3">
            <dt className="text-xs text-muted">Bought</dt>
            <dd className="font-semibold tabular-nums">{formatRupees(totals.purchased_inr)}</dd>
          </div>
          <div className="rounded-xl bg-surface-muted px-2 py-3">
            <dt className="text-xs text-muted">Still to buy</dt>
            <dd className="font-semibold tabular-nums">{formatRupees(totals.to_buy_inr)}</dd>
          </div>
          <div
            className={
              over
                ? 'rounded-xl bg-red-50 px-2 py-3 dark:bg-red-950'
                : 'rounded-xl bg-brand-50 px-2 py-3 dark:bg-brand-950'
            }
          >
            <dt className="text-xs text-muted">{over ? 'Over budget' : 'Left in budget'}</dt>
            <dd className="font-semibold tabular-nums">
              {formatRupees(Math.abs(totals.remaining_budget_inr))}
            </dd>
          </div>
        </dl>
        {totals.unpriced_items > 0 && (
          <p className="text-sm text-muted">
            {totals.unpriced_items} item{totals.unpriced_items === 1 ? ' has' : 's have'} no price
            and {totals.unpriced_items === 1 ? 'is' : 'are'} not counted.
          </p>
        )}
        <p className="text-xs text-muted">
          Budget: your daily ₹ budget × 7. Costs are estimates from editable typical prices, not
          market prices;{' '}
          <Link
            to="/calculator/prices"
            className="font-medium text-brand-700 hover:underline dark:text-brand-300"
          >
            set the prices you pay
          </Link>
          .
        </p>
      </CardContent>
    </Card>
  )
}

function MakeList({
  week,
  plans,
  busy,
  error,
  onMake,
}: {
  week: string
  plans: DietPlanSummary[]
  busy: boolean
  error: string | null
  onMake: (planId: number) => void
}) {
  const followed = plans.find((plan) => plan.is_active) ?? plans[0]
  const [planId, setPlanId] = useState(followed?.id ?? 0)
  if (plans.length === 0) {
    return (
      <Card>
        <EmptyState
          icon={ShoppingBasket}
          title="Save a diet plan first"
          description="The grocery list is the foods of your saved diet plan for a week."
          action={
            <Link to="/diet" className={buttonVariants()}>
              Go to the Diet Planner
            </Link>
          }
        />
      </Card>
    )
  }
  return (
    <Card>
      <EmptyState
        icon={ShoppingBasket}
        title={`No list for ${week} yet`}
        description="Make one from a saved diet plan: 7 days of its foods, with dishes such as cooked rice as the raw ingredients you buy, rounded up to amounts you can buy."
      >
        <form
          className="space-y-3 text-left"
          onSubmit={(event) => {
            event.preventDefault()
            onMake(planId)
          }}
        >
          <Select
            label="Diet plan"
            value={String(planId)}
            options={plans.map((plan) => ({
              value: String(plan.id),
              label: plan.is_active ? `${plan.name} (the plan you follow)` : plan.name,
            }))}
            onChange={(event) => setPlanId(Number(event.target.value))}
          />
          {error && <Alert tone="danger">{error}</Alert>}
          <Button type="submit" icon={ShoppingBasket} loading={busy} fullWidth>
            Make the grocery list
          </Button>
        </form>
      </EmptyState>
    </Card>
  )
}

export default function GroceryPlannerPage() {
  const thisWeek = weekStart(todayLocal())
  const [week, setWeek] = useState(thisWeek)
  const [hideBought, setHideBought] = useState(false)
  const [confirming, setConfirming] = useState(false)
  const queryClient = useQueryClient()
  const toast = useToast()
  const listKey = [...GROCERY_QUERY_KEY, week]

  const list = useQuery({
    queryKey: listKey,
    queryFn: ({ signal }) => getGroceryList(week, signal),
  })
  const history = useQuery({
    queryKey: [...PLAN_HISTORY_QUERY_KEY, 'saved'],
    queryFn: ({ signal }) => getPlanHistory({ limit: 50 }, signal),
  })
  const savedPlans = (history.data?.items ?? []).filter((plan) => plan.status === 'saved')
  const none = list.error instanceof ApiError && list.error.status === 404
  const data = list.data

  const make = useMutation({
    mutationFn: (planId?: number) => generateGroceryList(week, planId),
    onSuccess: (made) => {
      queryClient.setQueryData(listKey, made)
      setConfirming(false)
      toast.success('Your grocery list is ready', { description: made.name })
    },
  })
  const update = useMutation({
    mutationFn: ({ item, change }: { item: GroceryItem; change: RowChange }) =>
      updateGroceryItem(item.id, {
        quantity: item.quantity,
        unit: item.unit,
        is_purchased: item.is_purchased,
        ...(item.is_custom
          ? {
              name: item.name,
              category_slug: item.category?.slug ?? null,
              estimated_cost_inr: item.estimated_cost_inr,
            }
          : {}),
        ...change,
      }),
    // Show the change at once (a ticked box stays ticked); the server's reply brings the
    // new costs and totals, and an error puts the item back.
    onMutate: async ({ item, change }) => {
      await queryClient.cancelQueries({ queryKey: listKey })
      const previous = queryClient.getQueryData<GroceryList>(listKey)
      if (previous) {
        queryClient.setQueryData<GroceryList>(listKey, {
          ...previous,
          items: previous.items.map((row) => (row.id === item.id ? { ...row, ...change } : row)),
        })
      }
      return { previous }
    },
    onSuccess: (updated) => queryClient.setQueryData(listKey, updated),
    onError: (error, _, context) => {
      if (context?.previous) queryClient.setQueryData(listKey, context.previous)
      toast.error(error.message)
    },
  })
  const remove = useMutation({
    mutationFn: (item: GroceryItem) => deleteGroceryItem(item.id),
    onSuccess: async (_, item) => {
      await queryClient.invalidateQueries({ queryKey: listKey })
      toast.success(`Removed ${item.name}`)
    },
    onError: (error) => toast.error(error.message),
  })
  const add = useMutation({
    mutationFn: (item: CustomGroceryItem) => addGroceryItem(item),
    onSuccess: (updated, item) => {
      queryClient.setQueryData(listKey, updated)
      toast.success(`Added ${item.name}`)
    },
  })

  const label = weekLabel(week, thisWeek)
  const visible = (data?.items ?? []).filter((item) => !hideBought || !item.is_purchased)
  const groups = groupByCategory(visible)
  const bought = (data?.items ?? []).filter((item) => item.is_purchased).length

  return (
    <>
      <PageHeader
        title="Grocery Planner"
        description="A weekly shopping list from your diet plan, with estimated costs against your budget."
      />

      <Card className="mb-6 flex items-center gap-3 p-3 sm:p-4">
        <Button
          variant="outline"
          size="icon"
          icon={ChevronLeft}
          aria-label="Previous week"
          onClick={() => setWeek(addDays(week, -7))}
        />
        <p className="min-w-0 flex-1 font-semibold" aria-live="polite">
          {label}
        </p>
        {week !== thisWeek && (
          <Button variant="secondary" onClick={() => setWeek(thisWeek)}>
            This week
          </Button>
        )}
        <Button
          variant="outline"
          size="icon"
          icon={ChevronRight}
          aria-label="Next week"
          disabled={week > thisWeek}
          onClick={() => setWeek(addDays(week, 7))}
        />
      </Card>

      {(list.isPending || history.isPending) && <Skeleton className="h-64 w-full" />}
      {list.isError && !none && <Alert tone="danger">{list.error.message}</Alert>}
      {none && history.data && (
        <MakeList
          key={week}
          week={weekName(week, thisWeek)}
          plans={savedPlans}
          busy={make.isPending}
          error={make.isError ? make.error.message : null}
          onMake={(planId) => make.mutate(planId)}
        />
      )}

      {data && (
        <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_22rem] lg:items-start">
          <div className="lg:col-start-2 lg:row-start-1">
            <Totals list={data} />
          </div>
          <div className="space-y-6 lg:col-start-1 lg:row-start-1">
            <Card>
              <CardHeader
                title={data.name}
                description={
                  data.diet_plan_name
                    ? `7 days of ${data.diet_plan_name}. ${bought} of ${data.items.length} bought.`
                    : `From a diet plan that has since been deleted. ${bought} of ${data.items.length} bought.`
                }
                action={
                  <Button
                    variant="outline"
                    size="sm"
                    icon={RefreshCw}
                    onClick={() => setConfirming(true)}
                  >
                    Make again
                  </Button>
                }
              />
              <CardContent className="space-y-5 pt-3">
                <Checkbox
                  label="Hide what I have bought"
                  checked={hideBought}
                  onChange={(event) => setHideBought(event.target.checked)}
                />
                {groups.length === 0 && (
                  <p className="text-sm text-muted">Everything on the list is bought.</p>
                )}
                {groups.map((group) => (
                  <section key={group.key} aria-labelledby={`group-${group.key}`}>
                    <h3
                      id={`group-${group.key}`}
                      className="text-xs font-semibold tracking-wide text-muted uppercase"
                    >
                      {group.name}
                    </h3>
                    <ul className="divide-y divide-border" aria-label={group.name}>
                      {group.items.map((item) => (
                        <GroceryItemRow
                          key={`${item.id}-${item.quantity}`}
                          item={item}
                          busy={
                            (update.isPending && update.variables?.item.id === item.id) ||
                            (remove.isPending && remove.variables?.id === item.id)
                          }
                          onChange={(change: RowChange) => update.mutate({ item, change })}
                          onRemove={() => remove.mutate(item)}
                        />
                      ))}
                    </ul>
                  </section>
                ))}
              </CardContent>
            </Card>
            <Card>
              <CardHeader
                title="Add your own item"
                description="Things that are not in the plan. Give a cost to count it in the total."
              />
              <CardContent className="pt-3">
                <AddItemForm
                  listId={data.id}
                  busy={add.isPending}
                  error={add.isError ? add.error.message : null}
                  onAdd={(item) => add.mutateAsync(item)}
                />
              </CardContent>
            </Card>
          </div>
        </div>
      )}

      <Modal
        open={confirming}
        onClose={() => setConfirming(false)}
        title="Make this week's list again?"
        description="Quantities are worked out again from the plan. Items you added and what you have bought are kept."
        size="sm"
        footer={
          <>
            <Button variant="ghost" onClick={() => setConfirming(false)}>
              Cancel
            </Button>
            <Button
              loading={make.isPending}
              onClick={() => make.mutate(data?.diet_plan_id ?? undefined)}
            >
              Make it again
            </Button>
          </>
        }
      >
        {make.isError && <Alert tone="danger">{make.error.message}</Alert>}
      </Modal>
    </>
  )
}
