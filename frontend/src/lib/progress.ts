import { z } from '@/lib/zod'

import { addDays, isLocalDate, todayLocal } from '@/lib/dates'
import { formatNumber } from '@/lib/format'
import { optionalNumber, requiredNumber } from '@/lib/validation'
import type { GoalProgress, ProgressInput, ProgressRecord } from '@/types/api'

export type MeasurementKey = 'waist_cm' | 'chest_cm' | 'arm_cm' | 'hip_cm' | 'body_fat_pct'
export type MetricKey = 'weight_kg' | MeasurementKey

export interface Metric {
  key: MetricKey
  label: string
  unit: string
  min: number
  max: number
}

// Same ranges as the API (backend/app/schemas/progress.py).
export const METRICS: readonly Metric[] = [
  { key: 'weight_kg', label: 'Weight', unit: 'kg', min: 25, max: 300 },
  { key: 'waist_cm', label: 'Waist', unit: 'cm', min: 30, max: 250 },
  { key: 'chest_cm', label: 'Chest', unit: 'cm', min: 30, max: 250 },
  { key: 'arm_cm', label: 'Arm', unit: 'cm', min: 10, max: 100 },
  { key: 'hip_cm', label: 'Hip', unit: 'cm', min: 30, max: 250 },
  { key: 'body_fat_pct', label: 'Body fat', unit: '%', min: 3, max: 70 },
]

export const MEASUREMENTS = METRICS.filter(
  (metric): metric is Metric & { key: MeasurementKey } => metric.key !== 'weight_kg',
)

export function metric(key: MetricKey): Metric {
  const found = METRICS.find((item) => item.key === key)
  if (!found) throw new Error(`Unknown metric: ${key}`)
  return found
}

const range = (m: Metric) => `Enter ${formatNumber(m.min)} to ${formatNumber(m.max)} ${m.unit}`
const optional = (key: MeasurementKey) => {
  const m = metric(key)
  return optionalNumber(m.min, m.max, `${range(m)}, or leave it empty`)
}

export const checkInSchema = z.object({
  recorded_on: z
    .string()
    .refine(isLocalDate, 'Choose a date')
    // The API accepts up to tomorrow in UTC; the form keeps to the user's own today.
    .refine((value) => value <= todayLocal(), 'The date cannot be in the future')
    .refine((value) => value >= '2000-01-01', 'Use a date in 2000 or later'),
  weight_kg: requiredNumber('Enter your weight', 25, 300, range(metric('weight_kg'))),
  waist_cm: optional('waist_cm'),
  chest_cm: optional('chest_cm'),
  arm_cm: optional('arm_cm'),
  hip_cm: optional('hip_cm'),
  body_fat_pct: optional('body_fat_pct'),
  notes: z.string().trim().max(500, 'Use at most 500 characters'),
})

export type CheckInValues = z.input<typeof checkInSchema>
export type CheckInOutput = z.output<typeof checkInSchema>

const text = (value: number | null | undefined) => (value == null ? '' : String(value))

/** Form values for a new check-in today, starting from the latest weight. */
export function newCheckIn(latestWeight: number | null, today: string = todayLocal()) {
  return {
    recorded_on: today,
    weight_kg: text(latestWeight),
    waist_cm: '',
    chest_cm: '',
    arm_cm: '',
    hip_cm: '',
    body_fat_pct: '',
    notes: '',
  } satisfies CheckInValues
}

export function recordValues(record: ProgressRecord): CheckInValues {
  return {
    recorded_on: record.recorded_on,
    weight_kg: text(record.weight_kg),
    waist_cm: text(record.waist_cm),
    chest_cm: text(record.chest_cm),
    arm_cm: text(record.arm_cm),
    hip_cm: text(record.hip_cm),
    body_fat_pct: text(record.body_fat_pct),
    notes: record.notes ?? '',
  }
}

export function toProgressInput(values: CheckInOutput): ProgressInput {
  return { ...values, notes: values.notes || null }
}

const MINUS = '\u2212'

/** "−0.4 kg", "+1.2 cm", "no change" */
export function formatDelta(value: number, unit: string): string {
  const rounded = Number(value.toFixed(1))
  if (rounded === 0) return 'no change'
  return `${rounded > 0 ? '+' : MINUS}${formatNumber(Math.abs(rounded))} ${unit}`
}

/** "61.5 kg", "22 %"; a dash when empty. */
export function formatMetric(value: number | null | undefined, unit: string): string {
  if (value == null) return '—'
  return unit === '%' ? `${formatNumber(value)} %` : `${formatNumber(value)} ${unit}`
}

/** One sentence about the goal, for the goal card. */
export function goalSentence(goal: GoalProgress): string {
  const left = Math.abs(goal.remaining_kg)
  if (goal.direction === 'maintain') {
    return goal.reached
      ? `You are within 1 kg of your ${formatNumber(goal.target_weight_kg)} kg target.`
      : `You are ${formatNumber(left)} kg ${goal.remaining_kg < 0 ? 'above' : 'below'} your ${formatNumber(goal.target_weight_kg)} kg target.`
  }
  if (goal.reached) return `You have reached your ${formatNumber(goal.target_weight_kg)} kg target.`
  const verb = goal.direction === 'lose' ? 'lose' : 'gain'
  const wrongWay =
    (goal.direction === 'lose' && goal.change_kg > 0) ||
    (goal.direction === 'gain' && goal.change_kg < 0)
  const moved = wrongWay
    ? ` Your weight has moved ${formatNumber(Math.abs(goal.change_kg))} kg the other way since your first check-in.`
    : ''
  return `${formatNumber(left)} kg to ${verb} to reach ${formatNumber(goal.target_weight_kg)} kg.${moved}`
}

export interface ComparisonRow {
  metric: Metric
  from: number | null
  to: number | null
  change: number | null
}

/** Each measurement in two check-ins, and how it changed. */
export function compareRecords(from: ProgressRecord, to: ProgressRecord): ComparisonRow[] {
  return METRICS.map((m) => {
    const a = from[m.key]
    const b = to[m.key]
    return { metric: m, from: a, to: b, change: a != null && b != null ? b - a : null }
  })
}

export type ChartRange = '30' | '90' | 'all'

/** Records from the last 30 or 90 days up to `today`, or all of them. */
export function inRange(
  records: readonly ProgressRecord[],
  chartRange: ChartRange,
  today: string = todayLocal(),
): ProgressRecord[] {
  if (chartRange === 'all') return [...records]
  const start = addDays(today, -Number(chartRange))
  return records.filter((record) => record.recorded_on >= start)
}
