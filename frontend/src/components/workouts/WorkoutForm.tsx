import { Dumbbell } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'

import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Checkbox } from '@/components/ui/Checkbox'
import { Select } from '@/components/ui/Select'
import { EXPERIENCE_OPTIONS, GOAL_OPTIONS, optionLabel } from '@/config/profile-options'
import { cn } from '@/lib/cn'
import {
  DAY_CHOICES,
  EQUIPMENT_OPTIONS,
  EQUIPMENT_PRESETS,
  SESSION_LENGTHS,
  SPLIT_OPTIONS,
  splitAllows,
} from '@/lib/workouts'
import type { Equipment, GenerateWorkoutRequest, Profile } from '@/types/api'

interface WorkoutFormProps {
  profile: Profile
  defaults: GenerateWorkoutRequest
  submitLabel: string
  busy: boolean
  error: string | null
  onSubmit: (request: GenerateWorkoutRequest) => void
  onCancel?: () => void
}

const sameSet = (a: readonly string[], b: readonly string[]) =>
  a.length === b.length && a.every((value) => b.includes(value))

/** Days, session length, equipment and split for a new plan; goal and experience come
 * from the profile. */
export function WorkoutForm({
  profile,
  defaults,
  submitLabel,
  busy,
  error,
  onSubmit,
  onCancel,
}: WorkoutFormProps) {
  const [days, setDays] = useState(defaults.days_per_week)
  const [minutes, setMinutes] = useState(defaults.session_duration_min)
  const [equipment, setEquipment] = useState<Equipment[]>(defaults.equipment)
  const [split, setSplit] = useState<GenerateWorkoutRequest['split']>(
    splitAllows(defaults.split, defaults.days_per_week) ? defaults.split : 'recommended',
  )
  const lengths = SESSION_LENGTHS.includes(minutes as (typeof SESSION_LENGTHS)[number])
    ? SESSION_LENGTHS
    : [...SESSION_LENGTHS, minutes].sort((a, b) => a - b)

  function toggle(piece: Equipment, on: boolean) {
    setEquipment((current) =>
      on ? [...current, piece] : current.filter((value) => value !== piece),
    )
  }

  function submit(event: FormEvent) {
    event.preventDefault()
    onSubmit({ split, days_per_week: days, session_duration_min: minutes, equipment })
  }

  return (
    <form noValidate onSubmit={submit} className="space-y-6" aria-label="Workout plan settings">
      <p className="rounded-xl bg-surface-muted px-4 py-3 text-sm">
        For <span className="font-medium">{optionLabel(GOAL_OPTIONS, profile.fitness_goal)}</span>,{' '}
        {optionLabel(EXPERIENCE_OPTIONS, profile.workout_experience).toLowerCase()}.{' '}
        <Link
          to="/profile"
          className="font-medium text-brand-700 hover:underline dark:text-brand-300"
        >
          Change these in My Profile
        </Link>
        .
      </p>

      <div className="grid gap-4 sm:grid-cols-3">
        <Select
          label="Training days a week"
          value={String(days)}
          options={DAY_CHOICES.map((value) => ({
            value: String(value),
            label: `${value} day${value === 1 ? '' : 's'}`,
          }))}
          onChange={(event) => {
            const next = Number(event.target.value)
            setDays(next)
            if (!splitAllows(split, next)) setSplit('recommended')
          }}
          hint="Leave at least one rest day."
        />
        <Select
          label="Time per session"
          value={String(minutes)}
          options={lengths.map((value) => ({ value: String(value), label: `${value} minutes` }))}
          onChange={(event) => setMinutes(Number(event.target.value))}
          hint="Including a short warm-up."
        />
        <Select
          label="Split"
          value={split}
          options={SPLIT_OPTIONS.map((option) => ({
            value: option.value,
            label: option.label,
            disabled: !option.days.includes(days),
          }))}
          onChange={(event) => setSplit(event.target.value as GenerateWorkoutRequest['split'])}
          hint={SPLIT_OPTIONS.find((option) => option.value === split)?.description}
        />
      </div>

      <fieldset>
        <legend className="text-sm font-medium">Equipment you have</legend>
        <p className="mt-0.5 text-xs text-muted">
          Bodyweight exercises are always included. Tick everything you can use.
        </p>
        <div className="mt-3 flex flex-wrap gap-2" role="group" aria-label="Quick choices">
          {EQUIPMENT_PRESETS.map((preset) => {
            const active = sameSet(preset.equipment, equipment)
            return (
              <button
                key={preset.label}
                type="button"
                aria-pressed={active}
                onClick={() => setEquipment(preset.equipment)}
                className={cn(
                  'rounded-full border px-3 py-1 text-sm font-medium transition-colors',
                  active
                    ? 'border-brand-600 bg-brand-50 text-brand-800 dark:border-brand-400 dark:bg-brand-950 dark:text-brand-200'
                    : 'border-border text-muted hover:bg-surface-muted hover:text-foreground',
                )}
              >
                {preset.label}
              </button>
            )
          })}
        </div>
        <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
          {EQUIPMENT_OPTIONS.map((option) => (
            <Checkbox
              key={option.value}
              label={option.label}
              checked={equipment.includes(option.value)}
              onChange={(event) => toggle(option.value, event.target.checked)}
            />
          ))}
        </div>
      </fieldset>

      {error && <Alert tone="danger">{error}</Alert>}
      <div className="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
        {onCancel && (
          <Button variant="ghost" onClick={onCancel}>
            Cancel
          </Button>
        )}
        <Button type="submit" icon={Dumbbell} loading={busy}>
          {submitLabel}
        </Button>
      </div>
    </form>
  )
}
