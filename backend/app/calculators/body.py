"""Body analysis engine: BMI, BMR, TDEE, daily calorie target and macronutrient targets.

Pure functions with no database or web-framework imports, so every rule is unit-tested
directly. All results are population-level estimates and are labelled as such.

Sources are listed in REFERENCES and in docs/ARCHITECTURE.md.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import StrEnum
from typing import Literal

from app.core.enums import ActivityLevel, Allergen, DietPreference, FitnessGoal, Gender

# --- Constants ---------------------------------------------------------------------

# Standard physical-activity multipliers applied to BMR.
ACTIVITY_FACTORS: dict[ActivityLevel, float] = {
    ActivityLevel.SEDENTARY: 1.2,
    ActivityLevel.LIGHTLY_ACTIVE: 1.375,
    ActivityLevel.MODERATELY_ACTIVE: 1.55,
    ActivityLevel.VERY_ACTIVE: 1.725,
    ActivityLevel.EXTRA_ACTIVE: 1.9,
}

ACTIVITY_LABELS: dict[ActivityLevel, str] = {
    ActivityLevel.SEDENTARY: "sedentary",
    ActivityLevel.LIGHTLY_ACTIVE: "lightly active",
    ActivityLevel.MODERATELY_ACTIVE: "moderately active",
    ActivityLevel.VERY_ACTIVE: "very active",
    ActivityLevel.EXTRA_ACTIVE: "extra active",
}

# Mifflin-St Jeor sex constant. "Other" uses the midpoint of the two published constants.
MIFFLIN_SEX_CONSTANT: dict[Gender, float] = {
    Gender.MALE: 5.0,
    Gender.FEMALE: -161.0,
    Gender.OTHER: -78.0,
}

KCAL_PER_KG_BODY_WEIGHT = 7700  # approximate energy content of 1 kg of body-weight change

DEFICIT_FRACTION, MAX_DEFICIT_KCAL = 0.20, 500.0
GAIN_SURPLUS_FRACTION, MAX_GAIN_SURPLUS_KCAL = 0.15, 500.0
MUSCLE_SURPLUS_FRACTION, MAX_MUSCLE_SURPLUS_KCAL = 0.10, 300.0

# Lowest daily intake FitPlanner will suggest without medical supervision.
MIN_INTAKE_KCAL: dict[Gender, float] = {
    Gender.MALE: 1500.0,
    Gender.FEMALE: 1200.0,
    Gender.OTHER: 1350.0,
}

PROTEIN_G_PER_KG: dict[FitnessGoal, float] = {
    FitnessGoal.WEIGHT_LOSS: 1.8,
    FitnessGoal.MUSCLE_BUILDING: 1.8,
    FitnessGoal.WEIGHT_GAIN: 1.6,
    FitnessGoal.WEIGHT_MAINTENANCE: 1.2,
    FitnessGoal.GENERAL_FITNESS: 1.2,
}
ACTIVE_PROTEIN_BONUS = 0.2  # maintenance / general fitness with 3+ workout days a week
PROTEIN_G_PER_KG_PREGNANCY = 1.1  # IOM DRI for pregnancy and lactation
PROTEIN_G_PER_KG_MEDICAL = 1.0  # moderate; some conditions (e.g. kidney disease) need less
PROTEIN_G_PER_KG_MINOR_MAX = 1.2
PROTEIN_REFERENCE_BMI = 25.0  # above this BMI, protein is based on the weight at BMI 25

FAT_ENERGY_SHARE = 0.25
MIN_FAT_ENERGY_SHARE = 0.20  # lower end of the 20-35 % acceptable range
MIN_CARBS_G = 130  # RDA for carbohydrate (adults)
FIBRE_G_PER_1000_KCAL = 14  # adequate intake

WHO_BMI_CUTOFFS = (18.5, 25.0, 30.0)
ASIAN_INDIAN_BMI_CUTOFFS = (18.0, 23.0, 25.0)

REFERENCES: tuple[str, ...] = (
    "Mifflin MD, St Jeor ST, et al. Am J Clin Nutr. 1990;51(2):241-247 (BMR equation).",
    "Katch FI, McArdle WD. Nutrition, Weight Control, and Exercise (lean-mass BMR equation).",
    "WHO. Obesity: preventing and managing the global epidemic. TRS 894, 2000 (BMI classes).",
    "WHO Expert Consultation. Lancet. 2004;363:157-163 (BMI in Asian populations).",
    "Misra A, et al. J Assoc Physicians India. 2009;57:163-170 (Asian-Indian BMI cut-offs).",
    "Jäger R, et al. J Int Soc Sports Nutr. 2017;14:20 (protein for exercising adults).",
    "ICMR-NIN. Nutrient Requirements for Indians, 2020 (protein RDA 0.83 g/kg/day).",
    "Institute of Medicine. Dietary Reference Intakes for Energy, Carbohydrate, Fiber, Fat, "
    "Fatty Acids, Cholesterol, Protein, and Amino Acids, 2005 (carbohydrate, fibre, pregnancy).",
)


# --- Data types --------------------------------------------------------------------


class BmiCategory(StrEnum):
    UNDERWEIGHT = "underweight"
    NORMAL = "normal"
    OVERWEIGHT = "overweight"
    OBESE = "obese"


Severity = Literal["info", "caution", "important"]


class InvalidBodyDataError(ValueError):
    """Input outside the ranges the equations are meant for."""


@dataclass(frozen=True, slots=True)
class BodyMetricsInput:
    age: int
    gender: Gender
    height_cm: float
    weight_kg: float
    target_weight_kg: float
    activity_level: ActivityLevel
    fitness_goal: FitnessGoal
    body_fat_pct: float | None = None
    workout_days_per_week: int = 0
    is_pregnant_or_breastfeeding: bool = False
    has_medical_condition: bool = False
    # Optional: only used for dietary advisories; the numbers do not depend on them.
    diet_preference: DietPreference | None = None
    allergies: frozenset[Allergen] = frozenset()


@dataclass(frozen=True, slots=True)
class CalculationStep:
    key: str
    label: str
    formula: str
    value: float
    unit: str
    explanation: str


@dataclass(frozen=True, slots=True)
class Advisory:
    code: str
    severity: Severity
    message: str


@dataclass(frozen=True, slots=True)
class BmiResult:
    value: float
    who_category: BmiCategory | None  # None for under-18s: adult categories do not apply
    asian_indian_category: BmiCategory | None
    healthy_weight_min_kg: float  # BMI 18.5 at this height
    healthy_weight_max_kg: float  # BMI 24.9 at this height


@dataclass(frozen=True, slots=True)
class MacroTargets:
    protein_g: int
    carbs_g: int
    fat_g: int
    fibre_g: int
    protein_pct: int
    carbs_pct: int
    fat_pct: int
    protein_g_per_kg: float
    protein_reference_weight_kg: float


@dataclass(frozen=True, slots=True)
class BodyAnalysis:
    bmi: BmiResult
    bmr_kcal: int
    bmr_katch_mcardle_kcal: int | None
    activity_factor: float
    tdee_kcal: int
    calorie_target_kcal: int
    calorie_adjustment_kcal: int
    expected_weekly_change_kg: float
    weeks_to_target: int | None
    conservative_mode: bool
    macros: MacroTargets
    steps: tuple[CalculationStep, ...]
    advisories: tuple[Advisory, ...]
    references: tuple[str, ...] = REFERENCES


# --- Building blocks ---------------------------------------------------------------


def calculate_bmi(weight_kg: float, height_cm: float) -> float:
    return weight_kg / (height_cm / 100) ** 2


def weight_for_bmi(bmi: float, height_cm: float) -> float:
    return bmi * (height_cm / 100) ** 2


def classify_bmi(bmi: float, cutoffs: tuple[float, float, float]) -> BmiCategory:
    underweight_below, overweight_from, obese_from = cutoffs
    if bmi < underweight_below:
        return BmiCategory.UNDERWEIGHT
    if bmi < overweight_from:
        return BmiCategory.NORMAL
    if bmi < obese_from:
        return BmiCategory.OVERWEIGHT
    return BmiCategory.OBESE


def mifflin_st_jeor_bmr(weight_kg: float, height_cm: float, age: int, gender: Gender) -> float:
    return 10 * weight_kg + 6.25 * height_cm - 5 * age + MIFFLIN_SEX_CONSTANT[gender]


def katch_mcardle_bmr(weight_kg: float, body_fat_pct: float) -> float:
    lean_mass_kg = weight_kg * (1 - body_fat_pct / 100)
    return 370 + 21.6 * lean_mass_kg


def total_daily_energy_expenditure(bmr: float, activity_level: ActivityLevel) -> float:
    return bmr * ACTIVITY_FACTORS[activity_level]


def round_to(value: float, step: int) -> int:
    """Round half up to the nearest multiple of `step` (avoids banker's rounding)."""
    return int(math.floor(value / step + 0.5) * step)


def _fmt(value: float, decimals: int = 0) -> str:
    return f"{value:,.{decimals}f}"


def _validate(data: BodyMetricsInput) -> None:
    rules = [
        (13 <= data.age <= 100, "age must be between 13 and 100"),
        (100 <= data.height_cm <= 250, "height must be between 100 and 250 cm"),
        (25 <= data.weight_kg <= 300, "weight must be between 25 and 300 kg"),
        (25 <= data.target_weight_kg <= 300, "target weight must be between 25 and 300 kg"),
        (
            data.body_fat_pct is None or 3 <= data.body_fat_pct <= 70,
            "body fat must be between 3 and 70 %",
        ),
        (0 <= data.workout_days_per_week <= 7, "workout days must be between 0 and 7"),
    ]
    errors = [message for ok, message in rules if not ok]
    if errors:
        raise InvalidBodyDataError("; ".join(errors))


# --- Main entry point --------------------------------------------------------------


def analyse_body(data: BodyMetricsInput) -> BodyAnalysis:
    """Run the full analysis and return every number with its formula and caveats."""
    _validate(data)
    steps: list[CalculationStep] = []
    advisories: list[Advisory] = [
        Advisory(
            "estimate",
            "info",
            "These are estimates from population equations. Individual needs can differ by "
            "10% or more, so adjust after 2 to 3 weeks of tracking your weight.",
        )
    ]

    is_minor = data.age < 18
    conservative_mode = is_minor or data.is_pregnant_or_breastfeeding or data.has_medical_condition

    # 1. BMI ---------------------------------------------------------------------------
    bmi_raw = calculate_bmi(data.weight_kg, data.height_cm)
    bmi_value = round(bmi_raw, 1)
    height_m = data.height_cm / 100
    bmi = BmiResult(
        value=bmi_value,
        who_category=None if is_minor else classify_bmi(bmi_value, WHO_BMI_CUTOFFS),
        asian_indian_category=(
            None if is_minor else classify_bmi(bmi_value, ASIAN_INDIAN_BMI_CUTOFFS)
        ),
        healthy_weight_min_kg=round(weight_for_bmi(18.5, data.height_cm), 1),
        healthy_weight_max_kg=round(weight_for_bmi(24.9, data.height_cm), 1),
    )
    steps.append(
        CalculationStep(
            "bmi",
            "Body Mass Index",
            f"{_fmt(data.weight_kg, 1)} kg ÷ ({height_m:.2f} m)² = {bmi_value:.1f}",
            bmi_value,
            "kg/m²",
            "Weight relative to height. WHO adult ranges: under 18.5 underweight, 18.5 to "
            "24.9 normal, 25 to 29.9 overweight, 30 and above obese. For Asian Indians, health "
            "risks start at lower values (overweight from 23, obese from 25).",
        )
    )
    advisories.append(
        Advisory(
            "bmi_limitations",
            "info",
            "BMI cannot tell muscle from fat or show where fat is stored. It is a screening "
            "number, not an assessment of your health.",
        )
    )
    if is_minor:
        advisories.append(
            Advisory(
                "bmi_minor",
                "info",
                "Adult BMI categories do not apply under 18. Doctors use BMI-for-age "
                "percentiles instead.",
            )
        )

    # 2. BMR ---------------------------------------------------------------------------
    bmr = mifflin_st_jeor_bmr(data.weight_kg, data.height_cm, data.age, data.gender)
    constant = MIFFLIN_SEX_CONSTANT[data.gender]
    sign = "+" if constant >= 0 else "−"
    steps.append(
        CalculationStep(
            "bmr",
            f"BMR (Mifflin-St Jeor, {data.gender.value})",
            f"10 × {_fmt(data.weight_kg, 1)} + 6.25 × {_fmt(data.height_cm, 1)} − 5 × "
            f"{data.age} {sign} {abs(constant):.0f} = {_fmt(bmr)}",
            round(bmr),
            "kcal/day",
            "Energy your body uses at complete rest."
            + (
                " For 'other', FitPlanner uses the midpoint of the male and female constants, "
                "which is less precise."
                if data.gender is Gender.OTHER
                else ""
            ),
        )
    )

    bmr_katch: int | None = None
    if data.body_fat_pct is not None:
        lean_mass = data.weight_kg * (1 - data.body_fat_pct / 100)
        bmr_katch = round(katch_mcardle_bmr(data.weight_kg, data.body_fat_pct))
        steps.append(
            CalculationStep(
                "bmr_katch_mcardle",
                "BMR (Katch-McArdle, for comparison)",
                f"370 + 21.6 × {_fmt(lean_mass, 1)} kg lean mass = {_fmt(bmr_katch)}",
                bmr_katch,
                "kcal/day",
                "Uses your body-fat percentage. Shown for comparison only; targets use "
                "Mifflin-St Jeor.",
            )
        )

    # 3. TDEE --------------------------------------------------------------------------
    factor = ACTIVITY_FACTORS[data.activity_level]
    tdee = total_daily_energy_expenditure(bmr, data.activity_level)
    steps.append(
        CalculationStep(
            "tdee",
            "Maintenance calories (TDEE)",
            f"{_fmt(bmr)} × {factor} ({ACTIVITY_LABELS[data.activity_level]}) = {_fmt(tdee)}",
            round(tdee),
            "kcal/day",
            "Estimated calories to keep your weight stable at your activity level.",
        )
    )

    # 4. Calorie target ----------------------------------------------------------------
    target_raw, adjustment_text = _calorie_target(data, tdee, bmi_raw, advisories)
    calorie_target = round_to(target_raw, 10)
    adjustment = calorie_target - round(tdee)
    steps.append(
        CalculationStep(
            "calorie_target",
            "Daily calorie target",
            # Words, not "≈": clearer, and the sign is missing from many monospace fonts.
            f"{_fmt(tdee)} {adjustment_text}, rounded to the nearest 10 = {_fmt(calorie_target)}",
            calorie_target,
            "kcal/day",
            "Rounded to the nearest 10 kcal. Changes are kept moderate (at most 500 kcal a "
            "day) to protect muscle, energy levels and long-term habits.",
        )
    )

    weekly_change_raw = (calorie_target - tdee) * 7 / KCAL_PER_KG_BODY_WEIGHT
    weeks_to_target = _weeks_to_target(data, weekly_change_raw)

    # 5. Macros ------------------------------------------------------------------------
    macros = _macro_targets(data, calorie_target, bmi_raw, steps, advisories)

    _goal_sanity_advisories(data, advisories)
    if conservative_mode:
        _conservative_advisories(data, is_minor, advisories)
    _dietary_advisories(data, advisories)

    return BodyAnalysis(
        bmi=bmi,
        bmr_kcal=round(bmr),
        bmr_katch_mcardle_kcal=bmr_katch,
        activity_factor=factor,
        tdee_kcal=round(tdee),
        calorie_target_kcal=calorie_target,
        calorie_adjustment_kcal=adjustment,
        expected_weekly_change_kg=round(weekly_change_raw, 2),
        weeks_to_target=weeks_to_target,
        conservative_mode=conservative_mode,
        macros=macros,
        steps=tuple(steps),
        advisories=tuple(advisories),
    )


# --- Helpers -----------------------------------------------------------------------


def _calorie_target(
    data: BodyMetricsInput, tdee: float, bmi_raw: float, advisories: list[Advisory]
) -> tuple[float, str]:
    """Return (unrounded target, text describing the adjustment for the formula)."""
    goal = data.fitness_goal
    conservative = data.age < 18 or data.is_pregnant_or_breastfeeding or data.has_medical_condition

    if conservative:
        return tdee, "+ 0 (maintenance only, see warnings)"

    if goal is FitnessGoal.WEIGHT_LOSS:
        if bmi_raw < WHO_BMI_CUTOFFS[0]:
            advisories.append(
                Advisory(
                    "underweight_no_deficit",
                    "important",
                    "Your BMI is in the underweight range, so a calorie deficit is not "
                    "recommended. Your target is set to maintenance. Please talk to a doctor "
                    "if you still want to lose weight.",
                )
            )
            return tdee, "+ 0 (no deficit at an underweight BMI)"

        deficit = min(DEFICIT_FRACTION * tdee, MAX_DEFICIT_KCAL)
        target = tdee - deficit
        floor = MIN_INTAKE_KCAL[data.gender]
        if target >= floor:
            return target, f"− {_fmt(deficit)} (20% deficit, capped at 500)"
        if tdee > floor:
            advisories.append(
                Advisory(
                    "intake_floor",
                    "caution",
                    f"Your target was raised to {_fmt(floor)} kcal, the lowest intake "
                    "FitPlanner suggests without medical supervision. Adding activity is a "
                    "safer way to increase the deficit.",
                )
            )
            return floor, f"− {_fmt(tdee - floor)} (deficit limited by the {_fmt(floor)} minimum)"
        advisories.append(
            Advisory(
                "intake_floor",
                "caution",
                f"Your maintenance estimate is already at or below {_fmt(floor)} kcal, the "
                "lowest intake FitPlanner suggests without medical supervision, so it is not "
                "reduced further. Increasing daily activity is a safer way to lose weight.",
            )
        )
        return tdee, "+ 0 (already at the minimum recommended intake)"

    if goal is FitnessGoal.WEIGHT_GAIN:
        surplus = min(GAIN_SURPLUS_FRACTION * tdee, MAX_GAIN_SURPLUS_KCAL)
        return tdee + surplus, f"+ {_fmt(surplus)} (15% surplus, capped at 500)"

    if goal is FitnessGoal.MUSCLE_BUILDING:
        surplus = min(MUSCLE_SURPLUS_FRACTION * tdee, MAX_MUSCLE_SURPLUS_KCAL)
        return tdee + surplus, f"+ {_fmt(surplus)} (10% lean-gain surplus, capped at 300)"

    return tdee, "+ 0 (maintenance)"


def _weeks_to_target(data: BodyMetricsInput, weekly_change_kg: float) -> int | None:
    difference = data.target_weight_kg - data.weight_kg
    if abs(difference) < 0.05:
        return 0
    if abs(weekly_change_kg) < 0.01 or (difference > 0) != (weekly_change_kg > 0):
        return None
    return math.ceil(abs(difference) / abs(weekly_change_kg))


def _protein_factor(data: BodyMetricsInput) -> tuple[float, str]:
    if data.has_medical_condition:
        return PROTEIN_G_PER_KG_MEDICAL, "moderate amount because of a medical condition"
    if data.is_pregnant_or_breastfeeding:
        return PROTEIN_G_PER_KG_PREGNANCY, "recommended amount in pregnancy and breastfeeding"
    factor = PROTEIN_G_PER_KG[data.fitness_goal]
    reason = f"for {data.fitness_goal.value.replace('_', ' ')}"
    if (
        data.fitness_goal in (FitnessGoal.WEIGHT_MAINTENANCE, FitnessGoal.GENERAL_FITNESS)
        and data.workout_days_per_week >= 3
    ):
        factor += ACTIVE_PROTEIN_BONUS
        reason += " with 3+ workouts a week"
    if data.age < 18 and factor > PROTEIN_G_PER_KG_MINOR_MAX:
        factor, reason = PROTEIN_G_PER_KG_MINOR_MAX, "capped for under-18s"
    return round(factor, 2), reason


def _macro_targets(
    data: BodyMetricsInput,
    calorie_target: int,
    bmi_raw: float,
    steps: list[CalculationStep],
    advisories: list[Advisory],
) -> MacroTargets:
    # Protein ---------------------------------------------------------------------------
    if bmi_raw > PROTEIN_REFERENCE_BMI:
        reference_weight = weight_for_bmi(PROTEIN_REFERENCE_BMI, data.height_cm)
        advisories.append(
            Advisory(
                "protein_reference_weight",
                "info",
                f"Protein is based on {_fmt(reference_weight, 1)} kg (the weight at BMI 25 "
                "for your height) because protein needs follow lean mass, not total weight.",
            )
        )
    else:
        reference_weight = data.weight_kg
    factor, reason = _protein_factor(data)
    protein_g = round(factor * reference_weight)
    steps.append(
        CalculationStep(
            "protein",
            "Protein",
            f"{factor} g/kg × {_fmt(reference_weight, 1)} kg = {protein_g} g",
            protein_g,
            "g/day",
            f"{factor} g per kg ({reason}). This is above the ICMR-NIN adult RDA of 0.83 g/kg.",
        )
    )

    # Fat, then carbohydrates fill the remaining energy ----------------------------------
    fat_share = FAT_ENERGY_SHARE
    fat_g = round(calorie_target * fat_share / 9)
    carbs = (calorie_target - protein_g * 4 - fat_g * 9) / 4
    lowered_fat = False
    if carbs < MIN_CARBS_G:
        fat_share = MIN_FAT_ENERGY_SHARE
        fat_g = round(calorie_target * fat_share / 9)
        carbs = (calorie_target - protein_g * 4 - fat_g * 9) / 4
        lowered_fat = True
    carbs_g = max(0, round(carbs))

    steps.append(
        CalculationStep(
            "fat",
            "Fat",
            f"{fat_share:.0%} × {_fmt(calorie_target)} kcal ÷ 9 kcal/g = {fat_g} g",
            fat_g,
            "g/day",
            (
                "Lowered to 20% of energy (the bottom of the healthy 20 to 35% range) to leave "
                "room for carbohydrates."
                if lowered_fat
                else "25% of energy, within the healthy range of 20 to 35%."
            ),
        )
    )
    steps.append(
        CalculationStep(
            "carbs",
            "Carbohydrates",
            f"({_fmt(calorie_target)} − {protein_g} × 4 − {fat_g} × 9) ÷ 4 = {carbs_g} g",
            carbs_g,
            "g/day",
            "The remaining energy after protein (4 kcal/g) and fat (9 kcal/g).",
        )
    )
    if carbs_g < MIN_CARBS_G:
        advisories.append(
            Advisory(
                "low_carbohydrate",
                "caution",
                f"Carbohydrates come to {carbs_g} g, below the 130 g a day the brain normally "
                "relies on. Consider a smaller deficit or more activity instead.",
            )
        )

    fibre_g = round(calorie_target / 1000 * FIBRE_G_PER_1000_KCAL)
    steps.append(
        CalculationStep(
            "fibre",
            "Fibre",
            f"14 g × {_fmt(calorie_target)} kcal ÷ 1,000 = {fibre_g} g",
            fibre_g,
            "g/day",
            "14 g per 1,000 kcal, from whole grains, pulses, vegetables and fruit.",
        )
    )

    def share(grams: int, kcal_per_g: int) -> int:
        return round(grams * kcal_per_g / calorie_target * 100) if calorie_target else 0

    return MacroTargets(
        protein_g=protein_g,
        carbs_g=carbs_g,
        fat_g=fat_g,
        fibre_g=fibre_g,
        protein_pct=share(protein_g, 4),
        carbs_pct=share(carbs_g, 4),
        fat_pct=share(fat_g, 9),
        protein_g_per_kg=factor,
        protein_reference_weight_kg=round(reference_weight, 1),
    )


def _goal_sanity_advisories(data: BodyMetricsInput, advisories: list[Advisory]) -> None:
    lowest_healthy = weight_for_bmi(WHO_BMI_CUTOFFS[0], data.height_cm)
    if data.target_weight_kg < lowest_healthy and data.age >= 18:
        advisories.append(
            Advisory(
                "target_below_healthy_range",
                "caution",
                f"Your target weight ({_fmt(data.target_weight_kg, 1)} kg) is below the "
                f"healthy range for your height, which starts at {_fmt(lowest_healthy, 1)} kg.",
            )
        )

    goal = data.fitness_goal
    if goal is FitnessGoal.WEIGHT_LOSS and data.target_weight_kg > data.weight_kg:
        advisories.append(
            Advisory(
                "goal_direction_mismatch",
                "caution",
                "Your goal is weight loss, but your target weight is above your current "
                "weight. Please check your goal or target.",
            )
        )
    elif (
        goal in (FitnessGoal.WEIGHT_GAIN, FitnessGoal.MUSCLE_BUILDING)
        and data.target_weight_kg < data.weight_kg
    ):
        advisories.append(
            Advisory(
                "goal_direction_mismatch",
                "caution",
                "Your goal involves gaining weight, but your target weight is below your "
                "current weight. Please check your goal or target.",
            )
        )


def _dietary_advisories(data: BodyMetricsInput, advisories: list[Advisory]) -> None:
    """Notes for special dietary needs (brief §5). They do not change any number."""
    vegan = data.diet_preference is DietPreference.VEGAN
    if vegan:
        advisories.append(
            Advisory(
                "vegan_b12",
                "caution",
                "Plant foods do not provide vitamin B12, so a vegan diet needs a reliable "
                "source such as fortified foods or a supplement. Varied protein sources "
                "(pulses, soya, nuts and seeds) also help you reach your protein target.",
            )
        )
    if vegan or Allergen.MILK in data.allergies:
        advisories.append(
            Advisory(
                "dairy_free_calcium",
                "info",
                "Without dairy, include other calcium sources such as ragi (finger millet), "
                "calcium-set tofu or calcium-fortified foods.",
            )
        )
    if data.allergies:
        advisories.append(
            Advisory(
                "allergies",
                "caution",
                "FitPlanner leaves foods tagged with your allergens out of plans, but food "
                "data can be incomplete. Always check ingredient labels, and follow your "
                "doctor's advice if an allergy is severe.",
            )
        )


def _conservative_advisories(
    data: BodyMetricsInput, is_minor: bool, advisories: list[Advisory]
) -> None:
    if is_minor:
        advisories.append(
            Advisory(
                "minor",
                "important",
                "You are under 18 and still growing, so FitPlanner shows maintenance calories "
                "only. Please plan any diet change with a parent and a doctor or registered "
                "dietitian.",
            )
        )
    if data.is_pregnant_or_breastfeeding:
        advisories.append(
            Advisory(
                "pregnancy",
                "important",
                "Energy and protein needs rise during pregnancy and breastfeeding, and dieting "
                "is not advised. FitPlanner shows maintenance calories only. Follow your "
                "doctor's guidance.",
            )
        )
    if data.has_medical_condition:
        advisories.append(
            Advisory(
                "medical_condition",
                "important",
                "Because you reported a medical condition, FitPlanner shows maintenance "
                "calories and a moderate protein target only. Conditions such as diabetes or "
                "kidney, heart or thyroid disease change nutritional needs, so please consult "
                "your doctor or a registered dietitian.",
            )
        )
