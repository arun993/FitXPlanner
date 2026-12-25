// Real output of the backend engine (POST /calculator/body-analysis) for the two profiles
// described below. If the engine changes, regenerate them from that endpoint.
import type { BodyAnalysis } from '@/types/api'

/** The guest sample profile: female, 21 y, 160 cm, 52 kg → 56 kg, lightly active, weight gain. */
export const SAMPLE_ANALYSIS: BodyAnalysis = {
  bmi: {
    value: 20.3,
    who_category: 'normal',
    asian_indian_category: 'normal',
    healthy_weight_min_kg: 47.4,
    healthy_weight_max_kg: 63.7,
  },
  bmr_kcal: 1254,
  bmr_katch_mcardle_kcal: null,
  activity_factor: 1.375,
  tdee_kcal: 1724,
  calorie_target_kcal: 1980,
  calorie_adjustment_kcal: 256,
  expected_weekly_change_kg: 0.23,
  weeks_to_target: 18,
  conservative_mode: false,
  macros: {
    protein_g: 83,
    carbs_g: 288,
    fat_g: 55,
    fibre_g: 28,
    protein_pct: 17,
    carbs_pct: 58,
    fat_pct: 25,
    protein_g_per_kg: 1.6,
    protein_reference_weight_kg: 52.0,
  },
  steps: [
    {
      key: 'bmi',
      label: 'Body Mass Index',
      formula: '52.0 kg ÷ (1.60 m)² = 20.3',
      value: 20.3,
      unit: 'kg/m²',
      explanation:
        'Weight relative to height. WHO adult ranges: under 18.5 underweight, 18.5 to 24.9 normal, 25 to 29.9 overweight, 30 and above obese. For Asian Indians, health risks start at lower values (overweight from 23, obese from 25).',
    },
    {
      key: 'bmr',
      label: 'BMR (Mifflin-St Jeor, female)',
      formula: '10 × 52.0 + 6.25 × 160.0 − 5 × 21 − 161 = 1,254',
      value: 1254.0,
      unit: 'kcal/day',
      explanation: 'Energy your body uses at complete rest.',
    },
    {
      key: 'tdee',
      label: 'Maintenance calories (TDEE)',
      formula: '1,254 × 1.375 (lightly active) = 1,724',
      value: 1724.0,
      unit: 'kcal/day',
      explanation: 'Estimated calories to keep your weight stable at your activity level.',
    },
    {
      key: 'calorie_target',
      label: 'Daily calorie target',
      formula: '1,724 + 259 (15% surplus, capped at 500), rounded to the nearest 10 = 1,980',
      value: 1980.0,
      unit: 'kcal/day',
      explanation:
        'Rounded to the nearest 10 kcal. Changes are kept moderate (at most 500 kcal a day) to protect muscle, energy levels and long-term habits.',
    },
    {
      key: 'protein',
      label: 'Protein',
      formula: '1.6 g/kg × 52.0 kg = 83 g',
      value: 83.0,
      unit: 'g/day',
      explanation:
        '1.6 g per kg (for weight gain). This is above the ICMR-NIN adult RDA of 0.83 g/kg.',
    },
    {
      key: 'fat',
      label: 'Fat',
      formula: '25% × 1,980 kcal ÷ 9 kcal/g = 55 g',
      value: 55.0,
      unit: 'g/day',
      explanation: '25% of energy, within the healthy range of 20 to 35%.',
    },
    {
      key: 'carbs',
      label: 'Carbohydrates',
      formula: '(1,980 − 83 × 4 − 55 × 9) ÷ 4 = 288 g',
      value: 288.0,
      unit: 'g/day',
      explanation: 'The remaining energy after protein (4 kcal/g) and fat (9 kcal/g).',
    },
    {
      key: 'fibre',
      label: 'Fibre',
      formula: '14 g × 1,980 kcal ÷ 1,000 = 28 g',
      value: 28.0,
      unit: 'g/day',
      explanation: '14 g per 1,000 kcal, from whole grains, pulses, vegetables and fruit.',
    },
  ],
  advisories: [
    {
      code: 'estimate',
      severity: 'info',
      message:
        'These are estimates from population equations. Individual needs can differ by 10% or more, so adjust after 2 to 3 weeks of tracking your weight.',
    },
    {
      code: 'bmi_limitations',
      severity: 'info',
      message:
        'BMI cannot tell muscle from fat or show where fat is stored. It is a screening number, not an assessment of your health.',
    },
  ],
  references: [
    'Mifflin MD, St Jeor ST, et al. Am J Clin Nutr. 1990;51(2):241-247 (BMR equation).',
    'Katch FI, McArdle WD. Nutrition, Weight Control, and Exercise (lean-mass BMR equation).',
    'WHO. Obesity: preventing and managing the global epidemic. TRS 894, 2000 (BMI classes).',
    'WHO Expert Consultation. Lancet. 2004;363:157-163 (BMI in Asian populations).',
    'Misra A, et al. J Assoc Physicians India. 2009;57:163-170 (Asian-Indian BMI cut-offs).',
    'Jäger R, et al. J Int Soc Sports Nutr. 2017;14:20 (protein for exercising adults).',
    'ICMR-NIN. Nutrient Requirements for Indians, 2020 (protein RDA 0.83 g/kg/day).',
    'Institute of Medicine. Dietary Reference Intakes for Energy, Carbohydrate, Fiber, Fat, Fatty Acids, Cholesterol, Protein, and Amino Acids, 2005 (carbohydrate, fibre, pregnancy).',
  ],
}

/** Male, 16 y, 170 cm, 60 kg → 55 kg, weight loss: kept at maintenance. */
export const MINOR_ANALYSIS: BodyAnalysis = {
  bmi: {
    value: 20.8,
    who_category: null,
    asian_indian_category: null,
    healthy_weight_min_kg: 53.5,
    healthy_weight_max_kg: 72.0,
  },
  bmr_kcal: 1588,
  bmr_katch_mcardle_kcal: null,
  activity_factor: 1.375,
  tdee_kcal: 2183,
  calorie_target_kcal: 2180,
  calorie_adjustment_kcal: -3,
  expected_weekly_change_kg: -0.0,
  weeks_to_target: null,
  conservative_mode: true,
  macros: {
    protein_g: 72,
    carbs_g: 336,
    fat_g: 61,
    fibre_g: 31,
    protein_pct: 13,
    carbs_pct: 62,
    fat_pct: 25,
    protein_g_per_kg: 1.2,
    protein_reference_weight_kg: 60.0,
  },
  steps: [
    {
      key: 'bmi',
      label: 'Body Mass Index',
      formula: '60.0 kg ÷ (1.70 m)² = 20.8',
      value: 20.8,
      unit: 'kg/m²',
      explanation:
        'Weight relative to height. WHO adult ranges: under 18.5 underweight, 18.5 to 24.9 normal, 25 to 29.9 overweight, 30 and above obese. For Asian Indians, health risks start at lower values (overweight from 23, obese from 25).',
    },
    {
      key: 'bmr',
      label: 'BMR (Mifflin-St Jeor, male)',
      formula: '10 × 60.0 + 6.25 × 170.0 − 5 × 16 + 5 = 1,588',
      value: 1588.0,
      unit: 'kcal/day',
      explanation: 'Energy your body uses at complete rest.',
    },
    {
      key: 'tdee',
      label: 'Maintenance calories (TDEE)',
      formula: '1,588 × 1.375 (lightly active) = 2,183',
      value: 2183.0,
      unit: 'kcal/day',
      explanation: 'Estimated calories to keep your weight stable at your activity level.',
    },
    {
      key: 'calorie_target',
      label: 'Daily calorie target',
      formula: '2,183 + 0 (maintenance only, see warnings), rounded to the nearest 10 = 2,180',
      value: 2180.0,
      unit: 'kcal/day',
      explanation:
        'Rounded to the nearest 10 kcal. Changes are kept moderate (at most 500 kcal a day) to protect muscle, energy levels and long-term habits.',
    },
    {
      key: 'protein',
      label: 'Protein',
      formula: '1.2 g/kg × 60.0 kg = 72 g',
      value: 72.0,
      unit: 'g/day',
      explanation:
        '1.2 g per kg (capped for under-18s). This is above the ICMR-NIN adult RDA of 0.83 g/kg.',
    },
    {
      key: 'fat',
      label: 'Fat',
      formula: '25% × 2,180 kcal ÷ 9 kcal/g = 61 g',
      value: 61.0,
      unit: 'g/day',
      explanation: '25% of energy, within the healthy range of 20 to 35%.',
    },
    {
      key: 'carbs',
      label: 'Carbohydrates',
      formula: '(2,180 − 72 × 4 − 61 × 9) ÷ 4 = 336 g',
      value: 336.0,
      unit: 'g/day',
      explanation: 'The remaining energy after protein (4 kcal/g) and fat (9 kcal/g).',
    },
    {
      key: 'fibre',
      label: 'Fibre',
      formula: '14 g × 2,180 kcal ÷ 1,000 = 31 g',
      value: 31.0,
      unit: 'g/day',
      explanation: '14 g per 1,000 kcal, from whole grains, pulses, vegetables and fruit.',
    },
  ],
  advisories: [
    {
      code: 'estimate',
      severity: 'info',
      message:
        'These are estimates from population equations. Individual needs can differ by 10% or more, so adjust after 2 to 3 weeks of tracking your weight.',
    },
    {
      code: 'bmi_limitations',
      severity: 'info',
      message:
        'BMI cannot tell muscle from fat or show where fat is stored. It is a screening number, not an assessment of your health.',
    },
    {
      code: 'bmi_minor',
      severity: 'info',
      message:
        'Adult BMI categories do not apply under 18. Doctors use BMI-for-age percentiles instead.',
    },
    {
      code: 'minor',
      severity: 'important',
      message:
        'You are under 18 and still growing, so FitPlanner shows maintenance calories only. Please plan any diet change with a parent and a doctor or registered dietitian.',
    },
  ],
  references: [
    'Mifflin MD, St Jeor ST, et al. Am J Clin Nutr. 1990;51(2):241-247 (BMR equation).',
    'Katch FI, McArdle WD. Nutrition, Weight Control, and Exercise (lean-mass BMR equation).',
    'WHO. Obesity: preventing and managing the global epidemic. TRS 894, 2000 (BMI classes).',
    'WHO Expert Consultation. Lancet. 2004;363:157-163 (BMI in Asian populations).',
    'Misra A, et al. J Assoc Physicians India. 2009;57:163-170 (Asian-Indian BMI cut-offs).',
    'Jäger R, et al. J Int Soc Sports Nutr. 2017;14:20 (protein for exercising adults).',
    'ICMR-NIN. Nutrient Requirements for Indians, 2020 (protein RDA 0.83 g/kg/day).',
    'Institute of Medicine. Dietary Reference Intakes for Energy, Carbohydrate, Fiber, Fat, Fatty Acids, Cholesterol, Protein, and Amino Acids, 2005 (carbohydrate, fibre, pregnancy).',
  ],
}
