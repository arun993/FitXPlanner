import { zodResolver } from '@hookform/resolvers/zod'
import { Save } from 'lucide-react'
import { useState } from 'react'
import { useForm } from 'react-hook-form'

import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Textarea } from '@/components/ui/Textarea'
import { todayLocal } from '@/lib/dates'
import { applyApiErrors } from '@/lib/form-errors'
import {
  checkInSchema,
  MEASUREMENTS,
  toProgressInput,
  type CheckInOutput,
  type CheckInValues,
} from '@/lib/progress'
import type { ProgressInput } from '@/types/api'

const FIELDS = [
  'recorded_on',
  'weight_kg',
  'waist_cm',
  'chest_cm',
  'arm_cm',
  'hip_cm',
  'body_fat_pct',
  'notes',
] as const

const unit = (text: string) => <span className="pr-2.5">{text}</span>

interface CheckInFormProps {
  defaultValues: CheckInValues
  submitLabel: string
  /** Resolves when saved; a rejection is shown on the form. */
  onSubmit: (input: ProgressInput) => Promise<unknown>
  onCancel?: () => void
}

/** Weight (required), body measurements and body fat (optional) for one date. */
export function CheckInForm({ defaultValues, submitLabel, onSubmit, onCancel }: CheckInFormProps) {
  const [formError, setFormError] = useState<string | null>(null)
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<CheckInValues, unknown, CheckInOutput>({
    resolver: zodResolver(checkInSchema),
    defaultValues,
  })

  const submit = handleSubmit(async (values) => {
    setFormError(null)
    try {
      await onSubmit(toProgressInput(values))
    } catch (error) {
      setFormError(applyApiErrors(error, setError, FIELDS))
    }
  })

  return (
    <form noValidate onSubmit={submit} className="space-y-4">
      {formError && <Alert tone="danger">{formError}</Alert>}
      <div className="grid gap-4 sm:grid-cols-2">
        <Input
          label="Date"
          type="date"
          max={todayLocal()}
          min="2000-01-01"
          required
          error={errors.recorded_on?.message}
          {...register('recorded_on')}
        />
        <Input
          label="Weight"
          inputMode="decimal"
          required
          trailing={unit('kg')}
          error={errors.weight_kg?.message}
          {...register('weight_kg')}
        />
      </div>
      <fieldset>
        <legend className="text-sm font-medium">Measurements (optional)</legend>
        <p className="mt-0.5 text-xs text-muted">
          Measure at the same place each time: waist at the navel, arm at its widest relaxed.
        </p>
        <div className="mt-3 grid grid-cols-2 gap-4 sm:grid-cols-3">
          {MEASUREMENTS.map((m) => (
            <Input
              key={m.key}
              label={m.label}
              inputMode="decimal"
              trailing={unit(m.unit)}
              error={errors[m.key]?.message}
              {...register(m.key)}
            />
          ))}
        </div>
      </fieldset>
      <Textarea
        label="Notes (optional)"
        rows={2}
        error={errors.notes?.message}
        {...register('notes')}
      />
      <div className="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
        {onCancel && (
          <Button variant="ghost" onClick={onCancel}>
            Cancel
          </Button>
        )}
        <Button type="submit" icon={Save} loading={isSubmitting}>
          {submitLabel}
        </Button>
      </div>
    </form>
  )
}
