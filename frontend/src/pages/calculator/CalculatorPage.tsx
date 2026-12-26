import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { Calculator, ChevronDown, IndianRupee, TriangleAlert, X } from 'lucide-react'
import { useEffect, useId, useMemo, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router'

import { FoodSearch } from '@/components/foods/FoodSearch'
import { EnergySplit, NutrientList } from '@/components/foods/NutritionFacts'
import { Alert } from '@/components/ui/Alert'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { buttonVariants } from '@/components/ui/button-variants'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { EmptyState } from '@/components/ui/EmptyState'
import { controlClasses } from '@/components/ui/field-utils'
import { PageHeader } from '@/components/ui/PageHeader'
import { getSection } from '@/config/sections'
import { useCurrentUser } from '@/hooks/useAuth'
import { useDebouncedValue } from '@/hooks/useDebouncedValue'
import {
  amountError,
  hasServing,
  loadItems,
  newItem,
  saveItems,
  toQuantity,
  type CalculatorItem,
} from '@/lib/calculator'
import { cn } from '@/lib/cn'
import {
  ALLERGEN_LABELS,
  DIET_CLASS_LABELS,
  dietAllows,
  PREPARATION_LABELS,
  servingLabel,
  sourceLabel,
} from '@/lib/foods'
import { formatNumber, formatRupees } from '@/lib/format'
import { FOOD_CALCULATION_QUERY_KEY, PROFILE_QUERY_KEY } from '@/lib/queryKeys'
import { ApiError } from '@/services/api'
import { calculateFoods } from '@/services/foods'
import { getProfile } from '@/services/profile'
import type {
  CalculatedFood,
  FoodCalculation,
  FoodQuantity,
  FoodSummary,
  Profile,
} from '@/types/api'

import { OwnFoodsCard } from './OwnFoodsCard'

const SECTION = getSection('calculator')

/** Set by the custom food and recipe pages: a food to add once the calculator opens. */
export interface CalculatorLocationState {
  addFood?: FoodSummary
}

/** Food ids the API reported as unknown (deleted since they were added). */
function unknownFoodIds(error: unknown, request: FoodQuantity[]): number[] {
  if (!(error instanceof ApiError)) return []
  return Object.keys(error.fieldErrors).flatMap((field) => {
    const match = /^items\.(\d+)\.food_id$/.exec(field)
    const item = match ? request[Number(match[1])] : undefined
    return item ? [item.food_id] : []
  })
}

function Warnings({ food, profile }: { food: FoodSummary; profile?: Profile }) {
  if (!profile) return null
  const allergens = food.allergens.filter((allergen) => profile.allergies.includes(allergen))
  const fitsDiet = dietAllows(profile.diet_preference, food.diet_class)
  if (allergens.length === 0 && fitsDiet) return null
  return (
    <p className="mt-1.5 flex flex-wrap gap-1.5">
      {allergens.map((allergen) => (
        <Badge key={allergen} tone="danger" icon={TriangleAlert}>
          Contains {ALLERGEN_LABELS[allergen]} (your allergy)
        </Badge>
      ))}
      {!fitsDiet && (
        <Badge tone="warning">{DIET_CLASS_LABELS[food.diet_class]}: not in your diet</Badge>
      )}
    </p>
  )
}

interface RowProps {
  item: CalculatorItem
  result?: CalculatedFood
  stale: boolean
  profile?: Profile
  onChange: (item: CalculatorItem) => void
  onRemove: () => void
}

function CalculatorRow({ item, result, stale, profile, onChange, onRemove }: RowProps) {
  const amountId = useId()
  const detailsId = useId()
  const [showDetails, setShowDetails] = useState(false)
  // The API's copy is fresher (a custom food may have been edited since it was added).
  const food = result?.food ?? item.food
  const error = amountError(item)

  return (
    <li className="py-4">
      <div className="flex flex-wrap items-start gap-x-4 gap-y-3">
        <div className="min-w-0 flex-1 basis-56">
          <p className="flex flex-wrap items-center gap-2 font-medium">
            {food.name}
            {food.is_own && <Badge tone="brand">Yours</Badge>}
          </p>
          <p className="text-xs text-muted">
            {sourceLabel(food.source, result?.source_ref ?? null)} ·{' '}
            {PREPARATION_LABELS[food.preparation]}
          </p>
          <Warnings food={food} profile={profile} />
        </div>
        <div className="flex items-start gap-2">
          <div>
            <label htmlFor={amountId} className="sr-only">
              Amount of {food.name}
            </label>
            <input
              id={amountId}
              inputMode="decimal"
              value={item.amount}
              aria-invalid={error ? true : undefined}
              aria-describedby={error ? `${amountId}-error` : undefined}
              onChange={(event) => onChange({ ...item, amount: event.target.value })}
              className={cn(controlClasses, 'w-24 text-right tabular-nums')}
            />
          </div>
          {hasServing(food) ? (
            <select
              aria-label={`Unit for ${food.name}`}
              value={item.unit}
              onChange={(event) =>
                onChange({ ...item, unit: event.target.value as CalculatorItem['unit'] })
              }
              className={cn(controlClasses, 'w-auto max-w-60 pr-8')}
            >
              <option value="serving">× {servingLabel(food)}</option>
              <option value="g">grams</option>
            </select>
          ) : (
            <span className="pt-2.5 text-sm text-muted">grams</span>
          )}
          <Button
            variant="ghost"
            size="icon"
            icon={X}
            aria-label={`Remove ${food.name}`}
            onClick={onRemove}
          />
        </div>
      </div>
      {error && (
        <p
          id={`${amountId}-error`}
          className="mt-1 text-right text-sm text-red-600 dark:text-red-400"
        >
          {error}
        </p>
      )}
      {result && !error && (
        <div
          className={cn(
            'mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm tabular-nums transition-opacity',
            stale && 'opacity-60',
          )}
        >
          <span className="font-semibold">{formatNumber(result.nutrients.kcal, 0)} kcal</span>
          <span>Protein {formatNumber(result.nutrients.protein_g)} g</span>
          <span>Carbs {formatNumber(result.nutrients.carbs_g)} g</span>
          <span>Fat {formatNumber(result.nutrients.fat_g)} g</span>
          {item.unit === 'serving' && (
            <span className="text-muted">{formatNumber(result.quantity_g)} g</span>
          )}
          {result.cost && (
            <span className="text-muted">Estimated {formatRupees(result.cost.inr)}</span>
          )}
          <button
            type="button"
            aria-expanded={showDetails}
            aria-controls={detailsId}
            onClick={() => setShowDetails((shown) => !shown)}
            className="ml-auto inline-flex items-center gap-1 text-sm font-medium text-brand-700 hover:underline dark:text-brand-300"
          >
            Details
            <ChevronDown
              className={cn('size-4 transition-transform', showDetails && 'rotate-180')}
              aria-hidden
            />
          </button>
        </div>
      )}
      {showDetails && (
        <div id={detailsId} className="mt-3 space-y-2 rounded-lg bg-surface-muted px-4 py-3">
          <h4 className="text-xs font-semibold text-muted uppercase">Per 100 g</h4>
          <NutrientList amounts={food.per_100g} label={`${food.name} per 100 g`} />
          <p className="text-xs text-muted">
            Source: {sourceLabel(food.source, result?.source_ref ?? null)}.
          </p>
          {result?.notes && <p className="text-xs text-muted">{result.notes}</p>}
          {result?.cost && <p className="text-xs text-muted">Price basis: {result.cost.basis}.</p>}
        </div>
      )}
    </li>
  )
}

function TotalsCard({
  data,
  stale,
  itemNames,
}: {
  data: FoodCalculation
  stale: boolean
  itemNames: Map<number, string>
}) {
  const unpriced = [...new Set(data.unpriced_food_ids)].map((id) => itemNames.get(id) ?? 'a food')
  return (
    <Card aria-busy={stale || undefined}>
      <CardHeader title="Total" description="For the foods and amounts you chose." />
      <CardContent className={cn('space-y-5 transition-opacity', stale && 'opacity-60')}>
        <p>
          <span className="text-4xl font-semibold tracking-tight tabular-nums">
            {formatNumber(data.total.kcal, 0)}
          </span>{' '}
          <span className="text-muted">kcal</span>
        </p>
        <EnergySplit amounts={data.total} />
        <NutrientList
          amounts={data.total}
          incomplete={data.incomplete_nutrients}
          hideEnergy
          label="Total nutrients"
        />
        {data.incomplete_nutrients.length > 0 && (
          <p className="text-xs text-muted">
            “At least”: some foods do not list this nutrient, so the total adds up only the foods
            that do.
          </p>
        )}
        <div className="rounded-lg border border-border p-3">
          <p className="flex items-center gap-2 text-sm font-medium">
            <IndianRupee className="size-4 text-muted" aria-hidden />
            Estimated cost:{' '}
            {data.total_cost_inr === null ? 'not known' : formatRupees(data.total_cost_inr)}
          </p>
          <p className="mt-1 text-xs text-muted">
            An estimate from editable typical prices, not a market price.
            {unpriced.length > 0 && ` No price yet for ${unpriced.join(', ')}.`}
          </p>
        </div>
      </CardContent>
    </Card>
  )
}

function useCalculation(request: FoodQuantity[]) {
  return useQuery({
    queryKey: [...FOOD_CALCULATION_QUERY_KEY, request],
    queryFn: ({ signal }) => calculateFoods(request, signal),
    enabled: request.length > 0,
    placeholderData: keepPreviousData,
  })
}

export default function CalculatorPage() {
  const user = useCurrentUser()
  const location = useLocation()
  const navigate = useNavigate()
  const addFood = (location.state as CalculatorLocationState | null)?.addFood
  const [items, setItems] = useState<CalculatorItem[]>(() => {
    const stored = loadItems(user.id)
    return addFood ? [...stored, newItem(addFood)] : stored
  })

  useEffect(() => saveItems(user.id, items), [user.id, items])
  useEffect(() => {
    // The food from the location state is in the list now; a reload must not add it again.
    if (addFood) void navigate(location.pathname, { replace: true, state: null })
  }, [addFood, location.pathname, navigate])

  const profile = useQuery({
    queryKey: PROFILE_QUERY_KEY,
    queryFn: ({ signal }) => getProfile(signal),
  })

  const valid = items.filter((item) => amountError(item) === null)
  const payloadKey = JSON.stringify(valid.map(toQuantity))
  const requestKey = useDebouncedValue(payloadKey, 300)
  const request = useMemo(() => JSON.parse(requestKey) as FoodQuantity[], [requestKey])
  const calculation = useCalculation(request)
  const stale = requestKey !== payloadKey || calculation.isPlaceholderData

  // Results come back in request order; match them to rows by position and food id.
  const results = new Map<string, CalculatedFood>()
  valid.forEach((item, index) => {
    const result = calculation.data?.items[index]
    if (result && result.food.id === item.food.id) results.set(item.key, result)
  })
  const names = new Map(items.map((item) => [item.food.id, item.food.name]))
  const missing = calculation.isError ? unknownFoodIds(calculation.error, request) : []

  const add = (food: FoodSummary) => setItems((current) => [...current, newItem(food)])
  const removeFood = (foodId: number) =>
    setItems((current) => current.filter((item) => item.food.id !== foodId))

  return (
    <>
      <PageHeader
        title={SECTION.label}
        description={SECTION.summary}
        actions={
          <Link to="/calculator/prices" className={buttonVariants({ variant: 'outline' })}>
            <IndianRupee className="size-4" aria-hidden />
            Your prices
          </Link>
        }
      />
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_22rem] lg:grid-rows-[auto_1fr]">
        <div className="min-w-0 lg:col-start-1">
          <Card>
            <CardHeader
              title="Foods"
              description="Values are each food's published composition per 100 g, multiplied by the grams."
            />
            <CardContent className="pt-4">
              <FoodSearch
                label="Add a food"
                hint="Hindi and regional names work too, for example dahi, arhar or bhindi."
                onSelect={add}
                warnAllergens={profile.data?.allergies}
                noMatches={
                  <p className="mt-1">
                    <Link
                      to="/calculator/foods/new"
                      className="font-medium text-brand-700 hover:underline dark:text-brand-300"
                    >
                      Add it as your own food
                    </Link>
                  </p>
                }
              />
              {items.length === 0 ? (
                <EmptyState
                  as="h3"
                  icon={Calculator}
                  title="No foods yet"
                  description="Search above and pick a food. Add as many as you like to total a meal or a whole day."
                  className="py-8"
                />
              ) : (
                <ul className="mt-2 divide-y divide-border" aria-label="Chosen foods">
                  {items.map((item) => (
                    <CalculatorRow
                      key={item.key}
                      item={item}
                      result={results.get(item.key)}
                      stale={stale}
                      profile={profile.data}
                      onChange={(next) =>
                        setItems((current) =>
                          current.map((row) => (row.key === next.key ? next : row)),
                        )
                      }
                      onRemove={() =>
                        setItems((current) => current.filter((row) => row.key !== item.key))
                      }
                    />
                  ))}
                </ul>
              )}
              {items.length > 1 && (
                <Button variant="ghost" size="sm" className="mt-2" onClick={() => setItems([])}>
                  Clear all
                </Button>
              )}
            </CardContent>
          </Card>
        </div>
        {/* Second in the page order, so on phones the total follows the food list. */}
        <div className="space-y-4 lg:sticky lg:top-24 lg:col-start-2 lg:row-span-2 lg:row-start-1 lg:self-start">
          {calculation.isError && (
            <Alert tone="danger" title="The totals could not be calculated">
              <p>{calculation.error.message}</p>
              {missing.length > 0 && (
                <Button
                  variant="outline"
                  size="sm"
                  className="mt-3"
                  onClick={() =>
                    setItems((current) => current.filter((item) => !missing.includes(item.food.id)))
                  }
                >
                  Remove foods that no longer exist
                </Button>
              )}
            </Alert>
          )}
          {items.length > 0 && calculation.data && (
            <TotalsCard data={calculation.data} stale={stale} itemNames={names} />
          )}
          <p className="text-xs text-muted">
            Sources: Indian Food Composition Tables 2017 (ICMR-NIN) and USDA SR28. Cooked dishes are
            computed from the raw food and its cooked weight. FitPlanner never asks an AI for
            nutrition values.
          </p>
        </div>
        <div className="min-w-0 lg:col-start-1">
          <OwnFoodsCard onAdd={add} onDeleted={removeFood} />
        </div>
      </div>
    </>
  )
}
