import type { AlertTone } from '@/components/ui/Alert'
import type {
  Advisory,
  AdvisorySeverity,
  BmiCategory,
  BodyAnalysis,
  FitnessGoal,
} from '@/types/api'

import { formatNumber } from './format'

export const BMI_CATEGORY_LABELS: Record<BmiCategory, string> = {
  underweight: 'Underweight',
  normal: 'Normal',
  overweight: 'Overweight',
  obese: 'Obese',
}

export const ADVISORY_TONES: Record<AdvisorySeverity, AlertTone> = {
  important: 'warning',
  caution: 'warning',
  info: 'info',
}

/** Advisories shown next to the BMI instead of in the general list. */
export const BMI_ADVISORY_CODES = new Set(['bmi_limitations', 'bmi_minor'])

export function advisoriesBySeverity(
  advisories: Advisory[],
  severity: AdvisorySeverity,
): Advisory[] {
  return advisories.filter((advisory) => advisory.severity === severity)
}

const GOAL_PHRASES: Record<FitnessGoal, string> = {
  weight_gain: 'for weight gain',
  weight_loss: 'for weight loss',
  muscle_building: 'for muscle building',
  weight_maintenance: 'to maintain your weight',
  general_fitness: 'for general fitness',
}

const signed = (value: number) =>
  `${value > 0 ? '+' : value < 0 ? '−' : '±'}${formatNumber(Math.abs(value))}`

/** "Maintenance 2,788 kcal, −498 kcal for weight loss" */
export function calorieTargetHint(analysis: BodyAnalysis, goal?: FitnessGoal): string {
  const maintenance = `Maintenance ${formatNumber(analysis.tdee_kcal)} kcal`
  if (analysis.conservative_mode) return `${maintenance}; kept at maintenance (see note)`
  if (Math.abs(analysis.calorie_adjustment_kcal) < 10) return maintenance
  const purpose = goal ? ` ${GOAL_PHRASES[goal]}` : ''
  return `${maintenance}, ${signed(analysis.calorie_adjustment_kcal)} kcal${purpose}`
}

/** One sentence about reaching the target weight with this calorie target. */
export function goalOutlook(analysis: BodyAnalysis, targetWeightKg?: number): string {
  const { weeks_to_target: weeks, expected_weekly_change_kg: weekly } = analysis
  const target = targetWeightKg === undefined ? 'your target' : `${formatNumber(targetWeightKg)} kg`
  if (weeks === 0) return 'You are at your target weight.'
  if (weeks !== null) {
    const direction = weekly < 0 ? 'losing' : 'gaining'
    const unit = weeks === 1 ? 'week' : 'weeks'
    // Two decimals: rounding 0.45 kg to "0.5" would overstate a safe rate of loss.
    const rate = formatNumber(Math.abs(weekly), 2)
    return `About ${weeks} ${unit} to reach ${target}, ${direction} about ${rate} kg a week.`
  }
  if (analysis.conservative_mode) {
    return 'Your calories are kept at maintenance, so no timeline to your target is estimated.'
  }
  if (Math.abs(analysis.calorie_adjustment_kcal) < 10) {
    return 'At maintenance calories your weight should stay about the same.'
  }
  return 'This calorie target does not move you towards your target weight. Check your goal and target weight in My Profile.'
}
