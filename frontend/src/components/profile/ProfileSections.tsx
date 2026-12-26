import { IndianRupee, X } from 'lucide-react'
import { useEffect } from 'react'
import { useFormContext, useWatch } from 'react-hook-form'

import { FoodSearch } from '@/components/foods/FoodSearch'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Checkbox } from '@/components/ui/Checkbox'
import { ChoiceCards } from '@/components/ui/ChoiceCards'
import { Input } from '@/components/ui/Input'
import { Select } from '@/components/ui/Select'
import {
  ACTIVITY_LEVEL_OPTIONS,
  ALLERGEN_OPTIONS,
  DAILY_ACTIVITY_OPTIONS,
  DIET_OPTIONS,
  EXPERIENCE_OPTIONS,
  GENDER_OPTIONS,
  GOAL_OPTIONS,
} from '@/config/profile-options'
import type { ProfileFormInput, ProfileFormOutput } from '@/lib/profile-form'
import type { FoodRef, FoodSummary } from '@/types/api'

// Every section reads the surrounding <FormProvider>, so onboarding can show one section per
// step and the profile page can show them all.

function useProfileForm() {
  return useFormContext<ProfileFormInput, unknown, ProfileFormOutput>()
}

const unit = (text: string) => <span className="pr-2.5">{text}</span>

export function BodySection() {
  const {
    register,
    formState: { errors },
  } = useProfileForm()

  return (
    <div className="grid gap-5 sm:grid-cols-2">
      <Input
        label="Age"
        inputMode="numeric"
        trailing={unit('years')}
        error={errors.age?.message}
        {...register('age')}
      />
      <ChoiceCards
        legend="Gender"
        choices={GENDER_OPTIONS}
        columns={3}
        error={errors.gender?.message}
        className="sm:col-span-2"
        {...register('gender')}
      />
      <Input
        label="Height"
        inputMode="decimal"
        trailing={unit('cm')}
        error={errors.height_cm?.message}
        {...register('height_cm')}
      />
      <Input
        label="Current weight"
        inputMode="decimal"
        trailing={unit('kg')}
        error={errors.current_weight_kg?.message}
        {...register('current_weight_kg')}
      />
      <Input
        label="Body fat (optional)"
        inputMode="decimal"
        trailing={unit('%')}
        hint="Only if you know it from a reliable measurement. Leave it empty otherwise."
        error={errors.body_fat_pct?.message}
        {...register('body_fat_pct')}
      />
    </div>
  )
}

export function LifestyleSection() {
  const {
    register,
    formState: { errors },
  } = useProfileForm()

  return (
    <div className="grid gap-5 sm:grid-cols-2">
      <ChoiceCards
        legend="Activity level"
        choices={ACTIVITY_LEVEL_OPTIONS}
        error={errors.activity_level?.message}
        className="sm:col-span-2"
        {...register('activity_level')}
      />
      <Select
        label="On a normal day you are"
        placeholder="Choose one"
        options={DAILY_ACTIVITY_OPTIONS}
        error={errors.daily_activity?.message}
        containerClassName="sm:col-span-2"
        {...register('daily_activity')}
      />
      <Input
        label="Workouts per week"
        inputMode="numeric"
        trailing={unit('days')}
        error={errors.workout_days_per_week?.message}
        {...register('workout_days_per_week')}
      />
      <Select
        label="Training experience"
        placeholder="Choose one"
        options={EXPERIENCE_OPTIONS}
        error={errors.workout_experience?.message}
        {...register('workout_experience')}
      />
    </div>
  )
}

export function GoalSection() {
  const {
    register,
    control,
    trigger,
    getFieldState,
    formState: { errors },
  } = useProfileForm()
  const goal = useWatch({ control, name: 'fitness_goal' })
  const currentWeight = useWatch({ control, name: 'current_weight_kg' })

  // "Target must be below your current weight" depends on the goal and the current weight:
  // re-check a shown target error when either changes, so it does not go stale.
  useEffect(() => {
    if (getFieldState('target_weight_kg').error) void trigger('target_weight_kg')
  }, [goal, currentWeight, getFieldState, trigger])

  return (
    <div className="grid gap-5 sm:grid-cols-2">
      <ChoiceCards
        legend="Fitness goal"
        choices={GOAL_OPTIONS}
        error={errors.fitness_goal?.message}
        className="sm:col-span-2"
        {...register('fitness_goal')}
      />
      <Input
        label="Target weight"
        inputMode="decimal"
        trailing={unit('kg')}
        error={errors.target_weight_kg?.message}
        {...register('target_weight_kg')}
      />
      <Input
        label="Daily food budget"
        inputMode="decimal"
        icon={IndianRupee}
        trailing={unit('per day')}
        hint="What you can usually spend on food each day. Plans treat prices as estimates."
        error={errors.daily_budget_inr?.message}
        {...register('daily_budget_inr')}
      />
      <ChoiceCards
        legend="Diet type"
        choices={DIET_OPTIONS}
        error={errors.diet_preference?.message}
        className="sm:col-span-2"
        {...register('diet_preference')}
      />
      <ChoiceCards
        legend="Meals per day"
        choices={[
          { value: '3', label: '3 meals', description: 'Breakfast, lunch, dinner' },
          { value: '4', label: '4 meals', description: 'Plus an evening snack' },
          { value: '5', label: '5 meals', description: 'Plus two snacks' },
        ]}
        columns={3}
        error={errors.meals_per_day?.message}
        className="sm:col-span-2"
        {...register('meals_per_day')}
      />
    </div>
  )
}

export function HealthSection() {
  const { register, control } = useProfileForm()
  const gender = useWatch({ control, name: 'gender' })
  const pregnant = useWatch({ control, name: 'is_pregnant_or_breastfeeding' })
  const medical = useWatch({ control, name: 'has_medical_condition' })

  return (
    <div className="space-y-6">
      <fieldset>
        <legend className="text-sm font-medium">Food allergies</legend>
        <p className="mt-1 text-sm text-muted">
          Foods containing these are left out of every plan and suggestion.
        </p>
        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          {ALLERGEN_OPTIONS.map((option) => (
            <Checkbox
              key={option.value}
              label={option.label}
              value={option.value}
              {...register('allergies')}
            />
          ))}
        </div>
      </fieldset>

      <fieldset className="space-y-3">
        <legend className="text-sm font-medium">Health</legend>
        {gender !== 'male' && (
          <Checkbox
            label="I am pregnant or breastfeeding"
            {...register('is_pregnant_or_breastfeeding')}
          />
        )}
        <Checkbox
          label="I have a medical condition that affects my diet or exercise"
          description="For example diabetes, a heart, kidney or thyroid condition, or an eating disorder. You do not need to say which."
          {...register('has_medical_condition')}
        />
        {((gender !== 'male' && pregnant) || medical) && (
          <Alert tone="warning">
            FitPlanner will keep your calories at maintenance instead of a deficit or surplus.
            Please check your plan with a doctor or registered dietitian.
          </Alert>
        )}
      </fieldset>

      <FoodPreferences />
    </div>
  )
}

const MAX_FOOD_CHOICES = 50

interface FoodChoicesProps {
  label: string
  hint: string
  foods: FoodRef[]
  excludeIds: number[]
  error?: string
  onAdd: (food: FoodSummary) => void
  onRemove: (food: FoodRef) => void
}

function FoodChoices({ label, hint, foods, excludeIds, error, onAdd, onRemove }: FoodChoicesProps) {
  const full = foods.length >= MAX_FOOD_CHOICES
  return (
    <div className="space-y-3">
      <FoodSearch
        label={label}
        hint={full ? `You can choose up to ${MAX_FOOD_CHOICES} foods.` : hint}
        placeholder="Search foods"
        excludeIds={full ? undefined : excludeIds}
        onSelect={(food) => !full && onAdd(food)}
        error={error}
      />
      {foods.length > 0 && (
        <ul aria-label={label} className="flex flex-wrap gap-2">
          {foods.map((food) => (
            <li
              key={food.id}
              className="inline-flex items-center gap-1 rounded-full border border-border bg-surface-muted py-0.5 pr-0.5 pl-3 text-sm"
            >
              {food.name}
              <Button
                variant="ghost"
                size="icon-sm"
                icon={X}
                className="size-6 rounded-full"
                aria-label={`Remove ${food.name}`}
                onClick={() => onRemove(food)}
              />
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

/** Foods to favour and to avoid in plans; a food can be in one list at most. */
function FoodPreferences() {
  const {
    control,
    setValue,
    formState: { errors },
  } = useProfileForm()
  const preferred = useWatch({ control, name: 'preferred_foods' })
  const disliked = useWatch({ control, name: 'disliked_foods' })
  const chosen = [...preferred, ...disliked].map((food) => food.id)
  const update = (name: 'preferred_foods' | 'disliked_foods', foods: FoodRef[]) =>
    setValue(name, foods, { shouldDirty: true, shouldValidate: true })
  const ref = (food: FoodSummary): FoodRef => ({ id: food.id, name: food.name })

  return (
    <fieldset className="space-y-4">
      <legend className="text-sm font-medium">Foods you like and dislike</legend>
      <p className="-mt-2 text-sm text-muted">
        Diet plans will include foods you like where they fit and leave out foods you dislike.
      </p>
      <div className="grid gap-6 sm:grid-cols-2">
        <FoodChoices
          label="Foods you like"
          hint="For example paneer, poha or banana."
          foods={preferred}
          excludeIds={chosen}
          error={errors.preferred_foods?.message}
          onAdd={(food) => update('preferred_foods', [...preferred, ref(food)])}
          onRemove={(food) =>
            update(
              'preferred_foods',
              preferred.filter((item) => item.id !== food.id),
            )
          }
        />
        <FoodChoices
          label="Foods you dislike"
          hint="For example bitter gourd or brinjal."
          foods={disliked}
          excludeIds={chosen}
          error={errors.disliked_foods?.message}
          onAdd={(food) => update('disliked_foods', [...disliked, ref(food)])}
          onRemove={(food) =>
            update(
              'disliked_foods',
              disliked.filter((item) => item.id !== food.id),
            )
          }
        />
      </div>
    </fieldset>
  )
}

export const PROFILE_SECTION_COMPONENTS = {
  body: BodySection,
  lifestyle: LifestyleSection,
  goal: GoalSection,
  health: HealthSection,
} as const
