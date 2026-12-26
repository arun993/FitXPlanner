import { zodResolver } from '@hookform/resolvers/zod'
import { keepPreviousData, useQuery, useQueryClient } from '@tanstack/react-query'
import { Save, Scale, X } from 'lucide-react'
import { useMemo, useState } from 'react'
import { useFieldArray, useForm, useWatch, type Path } from 'react-hook-form'
import { Link, useNavigate, useParams } from 'react-router'

import { BackToCalculator } from '@/components/foods/BackToCalculator'
import { FoodSearch } from '@/components/foods/FoodSearch'
import { EnergySplit } from '@/components/foods/NutritionFacts'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { buttonVariants } from '@/components/ui/button-variants'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { controlClasses } from '@/components/ui/field-utils'
import { Input } from '@/components/ui/Input'
import { PageHeader } from '@/components/ui/PageHeader'
import { Select } from '@/components/ui/Select'
import { Skeleton } from '@/components/ui/Skeleton'
import { Textarea } from '@/components/ui/Textarea'
import { useDebouncedValue } from '@/hooks/useDebouncedValue'
import { useFoodCategories } from '@/hooks/useFoodCategories'
import { useRecheck } from '@/hooks/useRecheck'
import { useToast } from '@/hooks/useToast'
import { cn } from '@/lib/cn'
import { applyApiErrors } from '@/lib/form-errors'
import { MEAL_ROLE_LABELS } from '@/lib/foods'
import { formatNumber, formatRupees } from '@/lib/format'
import { PROFILE_FORM_VALIDATION } from '@/lib/profile-form'
import { FOOD_CALCULATION_QUERY_KEY, FOODS_QUERY_KEY } from '@/lib/queryKeys'
import {
  EMPTY_RECIPE,
  formToRecipe,
  rawWeight,
  recipeFormSchema,
  recipeToForm,
  type RecipeFormInput,
  type RecipeFormOutput,
} from '@/lib/recipe-form'
import { calculateFoods, getFood, saveRecipe } from '@/services/foods'
import type { FoodCategory, FoodDetail, FoodQuantity, NutrientAmounts } from '@/types/api'

import type { CalculatorLocationState } from './CalculatorPage'

const unit = (text: string) => <span className="pr-2.5">{text}</span>

const PREVIEW_ROWS: { key: keyof NutrientAmounts; label: string; unit: string }[] = [
  { key: 'kcal', label: 'Energy', unit: 'kcal' },
  { key: 'protein_g', label: 'Protein', unit: 'g' },
  { key: 'carbs_g', label: 'Carbohydrates', unit: 'g' },
  { key: 'fat_g', label: 'Fat', unit: 'g' },
  { key: 'fibre_g', label: 'Fibre', unit: 'g' },
]

interface PreviewProps {
  ingredients: RecipeFormInput['ingredients']
  totalYield: number
  servings: number
}

/**
 * What the saved recipe will contain, from the same calculator the API uses: the
 * ingredients' nutrients spread over the cooked weight.
 */
function RecipePreview({ ingredients, totalYield, servings }: PreviewProps) {
  const valid: FoodQuantity[] = ingredients
    .map((row) => ({ food_id: row.food_id, quantity_g: Number(row.quantity_g) }))
    .filter((row) => Number.isFinite(row.quantity_g) && row.quantity_g > 0)
  const requestKey = useDebouncedValue(JSON.stringify(valid), 300)
  const request = useMemo(() => JSON.parse(requestKey) as FoodQuantity[], [requestKey])
  const calculation = useQuery({
    queryKey: [...FOOD_CALCULATION_QUERY_KEY, request],
    queryFn: ({ signal }) => calculateFoods(request, signal),
    enabled: request.length > 0,
    placeholderData: keepPreviousData,
  })
  const total = calculation.data?.total
  const usable = total && totalYield >= 1 && servings >= 1 && request.length > 0
  const perServing = (value: number) => value / servings
  const per100g = (value: number) => (value * 100) / totalYield
  const cost = calculation.data?.total_cost_inr
  const allPriced = calculation.data?.unpriced_food_ids.length === 0

  return (
    <Card>
      <CardHeader
        title="Preview"
        description="Computed from the ingredients and the cooked weight when you save."
        as="h2"
      />
      <CardContent>
        {!usable ? (
          <p className="text-sm text-muted">
            Add ingredients and the cooked weight to see the nutrition.
          </p>
        ) : (
          <div className={cn('space-y-4', calculation.isPlaceholderData && 'opacity-60')}>
            <table className="w-full text-sm tabular-nums">
              <caption className="sr-only">Nutrition of the recipe</caption>
              <thead>
                <tr className="text-xs text-muted">
                  <th scope="col" className="py-1 text-left font-medium">
                    <span className="sr-only">Nutrient</span>
                  </th>
                  <th scope="col" className="py-1 text-right font-medium">
                    Per serving
                  </th>
                  <th scope="col" className="py-1 text-right font-medium">
                    Per 100 g
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {PREVIEW_ROWS.map((row) => {
                  const value = total[row.key] ?? 0
                  const digits = row.unit === 'kcal' ? 0 : 1
                  return (
                    <tr key={row.key}>
                      <th scope="row" className="py-1.5 text-left font-normal">
                        {row.label}
                      </th>
                      <td className="py-1.5 text-right font-medium">
                        {formatNumber(perServing(value), digits)} {row.unit}
                      </td>
                      <td className="py-1.5 text-right">
                        {formatNumber(per100g(value), digits)} {row.unit}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
            <EnergySplit amounts={total} />
            <p className="text-sm">
              One serving weighs {formatNumber(totalYield / servings)} g.
              {cost !== null && cost !== undefined && allPriced && (
                <> Estimated cost {formatRupees(cost / servings)} per serving.</>
              )}
            </p>
            {!allPriced && (
              <p className="text-xs text-muted">
                Some ingredients have no price, so there is no cost estimate.
              </p>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  )
}

const BASE_FIELDS: Path<RecipeFormInput>[] = [
  'name',
  'category_slug',
  'meal_role',
  'ingredients',
  'total_yield_g',
  'servings',
  'instructions',
]

interface RecipeFormProps {
  food?: FoodDetail
  categories: FoodCategory[]
}

function RecipeForm({ food, categories }: RecipeFormProps) {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const toast = useToast()
  const [formError, setFormError] = useState<string | null>(null)
  const form = useForm<RecipeFormInput, unknown, RecipeFormOutput>({
    resolver: zodResolver(recipeFormSchema),
    defaultValues: food ? recipeToForm(food) : EMPTY_RECIPE,
    ...PROFILE_FORM_VALIDATION,
  })
  const {
    register,
    control,
    setValue,
    formState: { errors, isSubmitting },
  } = form
  const rows = useFieldArray({ control, name: 'ingredients' })
  const ingredients = useWatch({ control, name: 'ingredients' })
  const [totalYield, servings] = useWatch({ control, name: ['total_yield_g', 'servings'] })
  const raw = rawWeight(ingredients)
  useRecheck(form, ['total_yield_g', 'servings'], [raw, totalYield, servings])

  const onSubmit = form.handleSubmit(async (values) => {
    setFormError(null)
    try {
      const saved = await saveRecipe(formToRecipe(values), food?.id)
      void queryClient.invalidateQueries({ queryKey: FOODS_QUERY_KEY })
      void queryClient.invalidateQueries({ queryKey: FOOD_CALCULATION_QUERY_KEY })
      toast.success(food ? `${saved.name} saved` : `${saved.name} created`)
      const state: CalculatorLocationState | null = food ? null : { addFood: saved }
      void navigate('/calculator', { state })
    } catch (error) {
      const rowFields = values.ingredients.flatMap((_, index) => [
        `ingredients.${index}.food_id` as const,
        `ingredients.${index}.quantity_g` as const,
      ])
      setFormError(applyApiErrors(error, form.setError, [...BASE_FIELDS, ...rowFields]))
    }
  })

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_20rem]">
      <form noValidate onSubmit={onSubmit} className="min-w-0 space-y-6">
        {formError && <Alert tone="danger">{formError}</Alert>}
        <Card>
          <CardHeader title="The dish" />
          <CardContent className="grid gap-5 sm:grid-cols-2">
            <Input
              label="Name"
              required
              placeholder="For example: Dal tadka"
              error={errors.name?.message}
              containerClassName="sm:col-span-2"
              {...register('name')}
            />
            <Select
              label="Category"
              options={categories.map((category) => ({
                value: category.slug,
                label: category.name,
              }))}
              error={errors.category_slug?.message}
              {...register('category_slug')}
            />
            <Select
              label="Kind of food"
              options={Object.entries(MEAL_ROLE_LABELS).map(([value, label]) => ({
                value,
                label,
              }))}
              {...register('meal_role')}
            />
          </CardContent>
        </Card>

        <Card>
          <CardHeader
            title="Ingredients"
            description="Weigh each ingredient as you put it in: raw rice and dal, not cooked."
          />
          <CardContent className="space-y-4">
            <FoodSearch
              label="Add an ingredient"
              excludeIds={[...ingredients.map((row) => row.food_id), ...(food ? [food.id] : [])]}
              onSelect={(picked) =>
                rows.append({ food_id: picked.id, name: picked.name, quantity_g: '100' })
              }
              error={errors.ingredients?.root?.message ?? errors.ingredients?.message}
            />
            {rows.fields.length > 0 && (
              <ul className="divide-y divide-border" aria-label="Ingredients">
                {rows.fields.map((row, index) => {
                  const rowErrors = errors.ingredients?.[index]
                  const error = rowErrors?.quantity_g?.message ?? rowErrors?.food_id?.message
                  const inputId = `ingredient-${row.id}`
                  return (
                    <li key={row.id} className="py-3">
                      <div className="flex items-center gap-3">
                        <label htmlFor={inputId} className="min-w-0 flex-1 truncate font-medium">
                          {row.name}
                        </label>
                        <div className="relative">
                          <input
                            id={inputId}
                            inputMode="decimal"
                            aria-invalid={error ? true : undefined}
                            aria-describedby={error ? `${inputId}-error` : undefined}
                            className={cn(controlClasses, 'w-28 pr-8 text-right tabular-nums')}
                            {...register(`ingredients.${index}.quantity_g`)}
                          />
                          <span className="pointer-events-none absolute inset-y-0 right-3 flex items-center text-sm text-muted">
                            g
                          </span>
                        </div>
                        <Button
                          variant="ghost"
                          size="icon"
                          icon={X}
                          aria-label={`Remove ${row.name}`}
                          onClick={() => rows.remove(index)}
                        />
                      </div>
                      {error && (
                        <p
                          id={`${inputId}-error`}
                          className="mt-1 text-sm text-red-600 dark:text-red-400"
                        >
                          {error}
                        </p>
                      )}
                    </li>
                  )
                })}
              </ul>
            )}
            <p className="text-sm text-muted" aria-live="polite">
              Ingredients weigh {formatNumber(raw)} g in total.
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader
            title="Cooked weight and servings"
            description="Cooking adds or removes water, so weigh the finished dish: 100 g of raw rice weighs about 285 g once boiled."
          />
          <CardContent className="grid gap-5 sm:grid-cols-2">
            <div className="space-y-2">
              <Input
                label="Cooked weight"
                required
                inputMode="decimal"
                trailing={unit('g')}
                error={errors.total_yield_g?.message}
                {...register('total_yield_g')}
              />
              {raw > 0 && (
                <Button
                  variant="ghost"
                  size="sm"
                  icon={Scale}
                  onClick={() =>
                    setValue('total_yield_g', String(raw), {
                      shouldDirty: true,
                      shouldValidate: true,
                    })
                  }
                >
                  Same as the ingredients ({formatNumber(raw)} g)
                </Button>
              )}
            </div>
            <Input
              label="Servings"
              required
              inputMode="numeric"
              error={errors.servings?.message}
              {...register('servings')}
            />
          </CardContent>
        </Card>

        <Card>
          <CardHeader title="Method (optional)" />
          <CardContent>
            <Textarea
              label="How to make it"
              error={errors.instructions?.message}
              {...register('instructions')}
            />
          </CardContent>
        </Card>

        <div className="flex justify-end gap-3">
          <Link to="/calculator" className={buttonVariants({ variant: 'ghost' })}>
            Cancel
          </Link>
          <Button type="submit" icon={Save} loading={isSubmitting}>
            {food ? 'Save changes' : 'Create recipe'}
          </Button>
        </div>
      </form>
      <div className="lg:sticky lg:top-24 lg:self-start">
        <RecipePreview
          ingredients={ingredients}
          totalYield={Number(totalYield)}
          servings={Number(servings)}
        />
      </div>
    </div>
  )
}

export default function RecipePage() {
  const { foodId } = useParams()
  const id = foodId === undefined ? undefined : Number(foodId)
  const editing = id !== undefined
  const categories = useFoodCategories()
  const existing = useQuery({
    queryKey: [...FOODS_QUERY_KEY, 'detail', id],
    queryFn: ({ signal }) => getFood(id as number, signal),
    enabled: editing && Number.isInteger(id),
  })
  const editable = existing.data?.kind === 'recipe' && existing.data.is_own
  const cannotEdit =
    editing && (!Number.isInteger(id) || existing.isError || (existing.data && !editable))

  return (
    <>
      <BackToCalculator />
      <PageHeader
        title={editing ? 'Edit your recipe' : 'Create a recipe'}
        description="FitPlanner adds up the ingredients' nutrients and spreads them over the cooked weight. Only you can see your recipes."
      />
      {cannotEdit ? (
        <Alert tone="danger" title="This recipe cannot be edited" className="max-w-3xl">
          Only your own recipes can be edited.{' '}
          <Link to="/calculator" className="font-medium underline">
            Back to the calculator
          </Link>
        </Alert>
      ) : categories.isError ? (
        <Alert tone="danger" title="The form could not be loaded" className="max-w-3xl">
          {categories.error.message}
        </Alert>
      ) : categories.data && (!editing || (existing.data && editable)) ? (
        <RecipeForm food={existing.data} categories={categories.data} />
      ) : (
        <Skeleton className="h-96 w-full max-w-3xl rounded-card" />
      )}
    </>
  )
}
