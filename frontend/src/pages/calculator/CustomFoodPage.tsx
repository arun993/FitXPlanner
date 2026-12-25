import { zodResolver } from '@hookform/resolvers/zod'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { IndianRupee, Save } from 'lucide-react'
import { useState } from 'react'
import { useForm, useWatch } from 'react-hook-form'
import { Link, useNavigate, useParams } from 'react-router'

import { BackToCalculator } from '@/components/foods/BackToCalculator'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { buttonVariants } from '@/components/ui/button-variants'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { Checkbox } from '@/components/ui/Checkbox'
import { Input } from '@/components/ui/Input'
import { PageHeader } from '@/components/ui/PageHeader'
import { Select } from '@/components/ui/Select'
import { Skeleton } from '@/components/ui/Skeleton'
import { ALLERGEN_OPTIONS } from '@/config/profile-options'
import { useFoodCategories } from '@/hooks/useFoodCategories'
import { useRecheck } from '@/hooks/useRecheck'
import { useToast } from '@/hooks/useToast'
import {
  CUSTOM_FOOD_FIELDS,
  customFoodFormField,
  customFoodFormSchema,
  EMPTY_CUSTOM_FOOD,
  foodToForm,
  formToCustomFood,
  type CustomFoodFormInput,
  type CustomFoodFormOutput,
} from '@/lib/custom-food-form'
import { applyApiErrors } from '@/lib/form-errors'
import { energyFromMacros, MEAL_ROLE_LABELS, PREPARATION_LABELS } from '@/lib/foods'
import { formatNumber } from '@/lib/format'
import { PROFILE_FORM_VALIDATION } from '@/lib/profile-form'
import { FOOD_CALCULATION_QUERY_KEY, FOODS_QUERY_KEY } from '@/lib/queryKeys'
import { getFood, saveCustomFood } from '@/services/foods'
import type { FoodCategory, FoodDetail } from '@/types/api'

import type { CalculatorLocationState } from './CalculatorPage'

const unit = (text: string) => <span className="pr-2.5">{text}</span>

const DIET_CLASS_OPTIONS = [
  { value: 'vegan', label: 'Vegan: no animal products' },
  { value: 'vegetarian', label: 'Vegetarian: may contain milk' },
  { value: 'eggetarian', label: 'Contains egg' },
  { value: 'non_vegetarian', label: 'Non-vegetarian: meat or fish' },
]

interface CustomFoodFormProps {
  food?: FoodDetail
  categories: FoodCategory[]
}

function CustomFoodForm({ food, categories }: CustomFoodFormProps) {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const toast = useToast()
  const [formError, setFormError] = useState<string | null>(null)
  const form = useForm<CustomFoodFormInput, unknown, CustomFoodFormOutput>({
    resolver: zodResolver(customFoodFormSchema),
    defaultValues: food ? foodToForm(food) : EMPTY_CUSTOM_FOOD,
    ...PROFILE_FORM_VALIDATION,
  })
  const {
    register,
    control,
    formState: { errors, isSubmitting },
  } = form
  const watched = useWatch({
    control,
    name: ['protein_g', 'carbs_g', 'fat_g', 'fibre_g', 'price_inr', 'price_quantity_g'],
  })
  const [protein, carbs, fat, fibre] = watched
  // These errors depend on other boxes; clear them as soon as those are fixed.
  useRecheck(form, ['kcal', 'fat_g', 'sugar_g', 'price_inr', 'price_quantity_g'], watched)
  const macros = [protein, carbs, fat, fibre].map((value) => Number(value || 0))
  const fromMacros = macros.every(Number.isFinite)
    ? energyFromMacros(macros[0], macros[1], macros[2], macros[3])
    : null

  const onSubmit = form.handleSubmit(async (values) => {
    setFormError(null)
    try {
      const saved = await saveCustomFood(formToCustomFood(values), food?.id)
      void queryClient.invalidateQueries({ queryKey: FOODS_QUERY_KEY })
      void queryClient.invalidateQueries({ queryKey: FOOD_CALCULATION_QUERY_KEY })
      toast.success(food ? `${saved.name} saved` : `${saved.name} added`)
      const state: CalculatorLocationState | null = food ? null : { addFood: saved }
      void navigate('/calculator', { state })
    } catch (error) {
      setFormError(applyApiErrors(error, form.setError, CUSTOM_FOOD_FIELDS, customFoodFormField))
    }
  })

  const categoryOptions = categories.map((category) => ({
    value: category.slug,
    label: category.name,
  }))

  return (
    <form noValidate onSubmit={onSubmit} className="space-y-6">
      {formError && <Alert tone="danger">{formError}</Alert>}
      <Card>
        <CardHeader title="The food" />
        <CardContent className="grid gap-5 sm:grid-cols-2">
          <Input
            label="Name"
            required
            placeholder="For example: Protein bar, peanut"
            error={errors.name?.message}
            containerClassName="sm:col-span-2"
            {...register('name')}
          />
          <Select
            label="Category"
            options={categoryOptions}
            error={errors.category_slug?.message}
            {...register('category_slug')}
          />
          <Select
            label="Who can eat it"
            options={DIET_CLASS_OPTIONS}
            error={errors.diet_class?.message}
            {...register('diet_class')}
          />
          <Select
            label="Kind of food"
            hint="Used when plans swap one food for a similar one."
            options={Object.entries(MEAL_ROLE_LABELS).map(([value, label]) => ({ value, label }))}
            {...register('meal_role')}
          />
          <Select
            label="State"
            options={Object.entries(PREPARATION_LABELS).map(([value, label]) => ({
              value,
              label,
            }))}
            {...register('preparation')}
          />
          <Input
            label="Serving unit"
            hint="How you usually measure it: bar, piece, cup, or g."
            error={errors.serving_unit?.message}
            {...register('serving_unit')}
          />
          <Input
            label="One serving weighs"
            inputMode="decimal"
            trailing={unit('g')}
            error={errors.serving_size_g?.message}
            {...register('serving_size_g')}
          />
        </CardContent>
      </Card>

      <Card>
        <CardHeader
          title="Nutrition per 100 g"
          description="Copy the per 100 g column of the label (per 100 ml for drinks). The calories are checked against protein, carbohydrate and fat."
        />
        <CardContent className="grid gap-5 sm:grid-cols-2">
          <Input
            label="Energy"
            required
            inputMode="decimal"
            trailing={unit('kcal')}
            hint={
              fromMacros !== null && fromMacros > 0
                ? `From the macronutrients: ${formatNumber(fromMacros, 0)} kcal`
                : undefined
            }
            error={errors.kcal?.message}
            containerClassName="sm:col-span-2"
            {...register('kcal')}
          />
          <Input
            label="Protein"
            required
            inputMode="decimal"
            trailing={unit('g')}
            error={errors.protein_g?.message}
            {...register('protein_g')}
          />
          <Input
            label="Carbohydrate"
            required
            inputMode="decimal"
            trailing={unit('g')}
            error={errors.carbs_g?.message}
            {...register('carbs_g')}
          />
          <Input
            label="Fat"
            required
            inputMode="decimal"
            trailing={unit('g')}
            error={errors.fat_g?.message}
            {...register('fat_g')}
          />
          <Input
            label="Fibre (optional)"
            inputMode="decimal"
            trailing={unit('g')}
            error={errors.fibre_g?.message}
            {...register('fibre_g')}
          />
          <Input
            label="Sugar (optional)"
            inputMode="decimal"
            trailing={unit('g')}
            error={errors.sugar_g?.message}
            {...register('sugar_g')}
          />
          <Input
            label="Sodium (optional)"
            inputMode="decimal"
            trailing={unit('mg')}
            error={errors.sodium_mg?.message}
            {...register('sodium_mg')}
          />
          <Input
            label="Calcium (optional)"
            inputMode="decimal"
            trailing={unit('mg')}
            error={errors.calcium_mg?.message}
            {...register('calcium_mg')}
          />
          <Input
            label="Iron (optional)"
            inputMode="decimal"
            trailing={unit('mg')}
            error={errors.iron_mg?.message}
            {...register('iron_mg')}
          />
        </CardContent>
      </Card>

      <Card>
        <CardHeader
          title="Allergens"
          description="Tick everything the label lists, including “may contain”."
        />
        <CardContent className="grid gap-3 sm:grid-cols-2">
          {ALLERGEN_OPTIONS.map((option) => (
            <Checkbox
              key={option.value}
              label={option.label}
              value={option.value}
              {...register('allergens')}
            />
          ))}
        </CardContent>
      </Card>

      <Card>
        <CardHeader
          title="Price (optional)"
          description="Your own estimate, used only for cost estimates."
        />
        <CardContent className="grid gap-5 sm:grid-cols-3">
          <Input
            label="Price"
            inputMode="decimal"
            icon={IndianRupee}
            error={errors.price_inr?.message}
            {...register('price_inr')}
          />
          <Input
            label="Buys"
            inputMode="decimal"
            trailing={unit('g')}
            error={errors.price_quantity_g?.message}
            {...register('price_quantity_g')}
          />
          <Input
            label="Pack name (optional)"
            placeholder="1 pack"
            error={errors.price_unit_label?.message}
            {...register('price_unit_label')}
          />
        </CardContent>
      </Card>

      <Card>
        <CardHeader title="Source" />
        <CardContent className="grid gap-5">
          <Input
            label="Where the values come from (optional)"
            placeholder="Pack label, brand name"
            error={errors.source_ref?.message}
            {...register('source_ref')}
          />
          <Input label="Note (optional)" error={errors.notes?.message} {...register('notes')} />
        </CardContent>
      </Card>

      <div className="flex justify-end gap-3">
        <Link to="/calculator" className={buttonVariants({ variant: 'ghost' })}>
          Cancel
        </Link>
        <Button type="submit" icon={Save} loading={isSubmitting}>
          {food ? 'Save changes' : 'Add food'}
        </Button>
      </div>
    </form>
  )
}

export default function CustomFoodPage() {
  const { foodId } = useParams()
  const id = foodId === undefined ? undefined : Number(foodId)
  const editing = id !== undefined
  const categories = useFoodCategories()
  const existing = useQuery({
    queryKey: [...FOODS_QUERY_KEY, 'detail', id],
    queryFn: ({ signal }) => getFood(id as number, signal),
    enabled: editing && Number.isInteger(id),
  })
  const editable = existing.data?.kind === 'custom' && existing.data.is_own
  const cannotEdit =
    editing && (!Number.isInteger(id) || existing.isError || (existing.data && !editable))
  // The form mounts once its choices (and the food being edited) are loaded, so every
  // select shows its saved value.
  const ready = categories.data && (!editing || (existing.data && editable))

  return (
    <>
      <BackToCalculator />
      <PageHeader
        title={editing ? 'Edit your food' : 'Add your own food'}
        description="For packaged foods and anything the database does not have. Only you can see your foods."
      />
      <div className="max-w-3xl">
        {cannotEdit ? (
          <Alert tone="danger" title="This food cannot be edited">
            Only your own custom foods can be edited.{' '}
            <Link to="/calculator" className="font-medium underline">
              Back to the calculator
            </Link>
          </Alert>
        ) : categories.isError ? (
          <Alert tone="danger" title="The form could not be loaded">
            {categories.error.message}
          </Alert>
        ) : ready ? (
          <CustomFoodForm food={existing.data} categories={categories.data} />
        ) : (
          <Skeleton className="h-96 w-full rounded-card" />
        )}
      </div>
    </>
  )
}
