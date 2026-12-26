import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { IndianRupee, RotateCcw, Save, X } from 'lucide-react'
import { useState } from 'react'

import { BackToCalculator } from '@/components/foods/BackToCalculator'
import { FoodSearch } from '@/components/foods/FoodSearch'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { EmptyState } from '@/components/ui/EmptyState'
import { Input } from '@/components/ui/Input'
import { PageHeader } from '@/components/ui/PageHeader'
import { Skeleton } from '@/components/ui/Skeleton'
import { useToast } from '@/hooks/useToast'
import { formatNumber, formatRupees } from '@/lib/format'
import {
  DIET_QUERY_KEY,
  FOOD_CALCULATION_QUERY_KEY,
  FOODS_QUERY_KEY,
  PRICES_QUERY_KEY,
} from '@/lib/queryKeys'
import { getFood } from '@/services/foods'
import { deletePrice, listPrices, setPrice } from '@/services/prices'
import type { FoodSummary, UserPrice } from '@/types/api'

const unit = (text: string) => <span className="pr-2.5">{text}</span>

/** "₹300 for 1,000 g" */
function priceText(price: number, grams: number, label?: string | null): string {
  return `${formatRupees(price)} for ${label ?? `${formatNumber(grams)} g`}`
}

interface Editing {
  food: FoodSummary
  price: string
  grams: string
}

function priceError(value: string): string | null {
  const number = Number(value)
  if (!value.trim()) return 'Enter the price'
  return Number.isFinite(number) && number >= 0 && number <= 100_000
    ? null
    : 'Enter ₹0 to ₹1,00,000'
}

function gramsError(value: string): string | null {
  const number = Number(value)
  if (!value.trim()) return 'Enter the grams'
  return Number.isFinite(number) && number >= 1 && number <= 100_000
    ? null
    : 'Enter 1 to 1,00,000 g'
}

export default function PricesPage() {
  const queryClient = useQueryClient()
  const toast = useToast()
  const [editing, setEditing] = useState<Editing | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const prices = useQuery({
    queryKey: PRICES_QUERY_KEY,
    queryFn: ({ signal }) => listPrices(signal),
  })

  function refresh() {
    // Every cost uses these prices.
    for (const queryKey of [
      PRICES_QUERY_KEY,
      FOODS_QUERY_KEY,
      DIET_QUERY_KEY,
      FOOD_CALCULATION_QUERY_KEY,
    ]) {
      void queryClient.invalidateQueries({ queryKey })
    }
  }

  const save = useMutation({
    mutationFn: (edit: Editing) => setPrice(edit.food.id, Number(edit.price), Number(edit.grams)),
    onSuccess: (saved) => {
      setEditing(null)
      refresh()
      toast.success(`Price saved for ${saved.food.name}`)
    },
  })
  const reset = useMutation({
    mutationFn: (row: UserPrice) => deletePrice(row.food.id),
    onSuccess: (_, row) => {
      refresh()
      toast.success(`${row.food.name} uses FitPlanner's estimate again`)
    },
  })

  async function choose(food: FoodSummary) {
    setNotice(null)
    save.reset()
    if (food.kind === 'recipe') {
      setNotice(
        `${food.name} is a dish: its cost comes from its ingredients. Set their prices instead.`,
      )
      return
    }
    if (food.is_own) {
      setNotice(`${food.name} is your own food: change its price on the food itself.`)
      return
    }
    const existing = prices.data?.find((row) => row.food.id === food.id)
    if (existing) {
      setEditing({
        food,
        price: String(existing.price_inr),
        grams: String(existing.price_quantity_g),
      })
      return
    }
    const detail = await getFood(food.id).catch(() => null)
    setEditing({
      food,
      price: detail?.cost?.price_inr != null ? String(detail.cost.price_inr) : '',
      grams: detail?.cost?.price_quantity_g != null ? String(detail.cost.price_quantity_g) : '1000',
    })
  }

  const errors = editing
    ? { price: priceError(editing.price), grams: gramsError(editing.grams) }
    : null

  return (
    <>
      <BackToCalculator />
      <PageHeader
        title="Your prices"
        description="Prices change by city, shop and season. Set what you pay, and every cost in FitPlanner uses it: the calculator, recipes, diet plans and best-value foods. They are still estimates."
      />
      <div className="grid max-w-4xl gap-6">
        <Card>
          <CardHeader title="Set a price" />
          <CardContent className="space-y-4 pt-3">
            <FoodSearch
              label="Food"
              placeholder="Search foods, e.g. paneer, milk or toor dal"
              onSelect={(food) => void choose(food)}
            />
            {notice && <Alert tone="info">{notice}</Alert>}
            {editing && errors && (
              <form
                noValidate
                className="space-y-4 rounded-xl border border-border p-4"
                onSubmit={(event) => {
                  event.preventDefault()
                  if (!errors.price && !errors.grams) save.mutate(editing)
                }}
              >
                <p className="font-medium">{editing.food.name}</p>
                <div className="grid gap-4 sm:grid-cols-2">
                  <Input
                    label="Price"
                    inputMode="decimal"
                    icon={IndianRupee}
                    value={editing.price}
                    error={editing.price ? (errors.price ?? undefined) : undefined}
                    onChange={(event) => setEditing({ ...editing, price: event.target.value })}
                  />
                  <Input
                    label="Buys"
                    inputMode="decimal"
                    trailing={unit('g')}
                    hint="Grams, or ml for milk and other drinks."
                    value={editing.grams}
                    error={editing.grams ? (errors.grams ?? undefined) : undefined}
                    onChange={(event) => setEditing({ ...editing, grams: event.target.value })}
                  />
                </div>
                {save.isError && <Alert tone="danger">{save.error.message}</Alert>}
                <div className="flex gap-2">
                  <Button
                    type="submit"
                    icon={Save}
                    loading={save.isPending}
                    disabled={Boolean(errors.price || errors.grams)}
                  >
                    Save price
                  </Button>
                  <Button variant="ghost" icon={X} onClick={() => setEditing(null)}>
                    Cancel
                  </Button>
                </div>
              </form>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader title="Prices you set" />
          <CardContent className="pt-3">
            {prices.isPending && <Skeleton className="h-24 w-full" />}
            {prices.isError && <Alert tone="danger">{prices.error.message}</Alert>}
            {prices.data?.length === 0 && (
              <EmptyState
                as="h3"
                icon={IndianRupee}
                title="None yet"
                description="FitPlanner uses its own typical prices until you set yours."
                className="py-6"
              />
            )}
            {prices.data && prices.data.length > 0 && (
              <ul className="divide-y divide-border" aria-label="Prices you set">
                {prices.data.map((row) => (
                  <li
                    key={row.food.id}
                    className="flex flex-wrap items-center gap-x-4 gap-y-2 py-3"
                  >
                    <div className="min-w-0 flex-1">
                      <p className="font-medium">{row.food.name}</p>
                      <p className="text-sm tabular-nums">
                        {priceText(row.price_inr, row.price_quantity_g)}
                        <span className="text-muted">
                          {' '}
                          · {formatRupees(row.per_100g_inr)} per 100 g
                        </span>
                      </p>
                      {row.default && (
                        <p className="text-xs text-muted">
                          FitPlanner estimate:{' '}
                          {priceText(
                            row.default.price_inr,
                            row.default.price_quantity_g,
                            row.default.price_unit_label,
                          )}
                        </p>
                      )}
                    </div>
                    <div className="flex gap-1">
                      <Button variant="ghost" size="sm" onClick={() => void choose(row.food)}>
                        Edit
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        icon={RotateCcw}
                        loading={reset.isPending && reset.variables?.food.id === row.food.id}
                        onClick={() => reset.mutate(row)}
                        aria-label={`Use FitPlanner's estimate for ${row.food.name}`}
                      >
                        Use estimate
                      </Button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>
    </>
  )
}
