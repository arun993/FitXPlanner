"""Body analysis engine. Expected values are worked out by hand from the published equations."""

import dataclasses

import pytest

from app.calculators import body
from app.calculators.body import (
    BmiCategory,
    BodyMetricsInput,
    InvalidBodyDataError,
    analyse_body,
    calculate_bmi,
    katch_mcardle_bmr,
    mifflin_st_jeor_bmr,
    round_to,
)
from app.core.enums import ActivityLevel, Allergen, DietPreference, FitnessGoal, Gender


def person(**overrides: object) -> BodyMetricsInput:
    """Reference adult: male, 25 y, 175 cm, 70 kg, moderately active, maintenance."""
    base = BodyMetricsInput(
        age=25,
        gender=Gender.MALE,
        height_cm=175,
        weight_kg=70,
        target_weight_kg=70,
        activity_level=ActivityLevel.MODERATELY_ACTIVE,
        fitness_goal=FitnessGoal.WEIGHT_MAINTENANCE,
    )
    return dataclasses.replace(base, **overrides)  # type: ignore[arg-type]


def advisory_codes(result: body.BodyAnalysis) -> set[str]:
    return {advisory.code for advisory in result.advisories}


# --- Building blocks ---------------------------------------------------------------


def test_bmi_formula() -> None:
    assert calculate_bmi(70, 175) == pytest.approx(22.857, abs=1e-3)


@pytest.mark.parametrize(
    ("gender", "expected"),
    [(Gender.MALE, 1673.75), (Gender.FEMALE, 1507.75), (Gender.OTHER, 1590.75)],
)
def test_mifflin_st_jeor_uses_sex_specific_constant(gender: Gender, expected: float) -> None:
    # 10 × 70 + 6.25 × 175 − 5 × 25 = 1668.75, then +5 / −161 / −78
    assert mifflin_st_jeor_bmr(70, 175, 25, gender) == pytest.approx(expected)


def test_katch_mcardle_uses_lean_mass() -> None:
    # 80 kg at 20 % fat = 64 kg lean mass; 370 + 21.6 × 64 = 1752.4
    assert katch_mcardle_bmr(80, 20) == pytest.approx(1752.4)


@pytest.mark.parametrize(
    ("value", "expected"), [(2585, 2590), (2584.9, 2580), (1333.44, 1330), (2399.55, 2400)]
)
def test_round_to_rounds_half_up(value: float, expected: int) -> None:
    assert round_to(value, 10) == expected


# --- Full analysis -----------------------------------------------------------------


def test_maintenance_reference_adult() -> None:
    result = analyse_body(person())

    assert result.bmi.value == 22.9
    assert result.bmi.who_category is BmiCategory.NORMAL
    assert result.bmi.asian_indian_category is BmiCategory.NORMAL
    assert result.bmr_kcal == 1674  # 1673.75
    assert result.tdee_kcal == 2594  # 1673.75 × 1.55 = 2594.31
    assert result.calorie_target_kcal == 2590
    assert result.macros.protein_g == 84  # 1.2 g/kg × 70 kg
    assert result.macros.fat_g == 72  # 25 % × 2590 / 9 = 71.9
    assert result.macros.carbs_g == 402  # (2590 − 336 − 648) / 4 = 401.5
    assert result.macros.fibre_g == 36  # 14 × 2.59
    assert result.weeks_to_target == 0
    assert result.conservative_mode is False


def test_weight_loss_uses_capped_deficit_and_reference_weight_for_protein() -> None:
    result = analyse_body(
        person(
            age=30,
            gender=Gender.FEMALE,
            height_cm=160,
            weight_kg=70,
            target_weight_kg=60,
            activity_level=ActivityLevel.SEDENTARY,
            fitness_goal=FitnessGoal.WEIGHT_LOSS,
        )
    )

    assert result.bmi.value == 27.3
    assert result.bmi.who_category is BmiCategory.OVERWEIGHT
    assert result.bmi.asian_indian_category is BmiCategory.OBESE  # Indian cut-off is 25
    assert result.bmr_kcal == 1389  # 700 + 1000 − 150 − 161
    assert result.tdee_kcal == 1667  # × 1.2 = 1666.8
    # Deficit = 20 % of 1666.8 = 333.4 (below the 500 cap) → 1333.4 → 1330
    assert result.calorie_target_kcal == 1330
    assert result.calorie_adjustment_kcal == -337
    assert result.expected_weekly_change_kg == pytest.approx(-0.31, abs=0.005)
    assert result.weeks_to_target == 33  # 10 kg ÷ 0.306 kg/week
    # BMI > 25, so protein uses the weight at BMI 25: 25 × 1.6² = 64 kg × 1.8 = 115 g
    assert result.macros.protein_reference_weight_kg == 64.0
    assert result.macros.protein_g == 115
    assert "protein_reference_weight" in advisory_codes(result)


def test_large_tdee_deficit_is_capped_at_500_kcal() -> None:
    result = analyse_body(
        person(
            height_cm=185,
            weight_kg=100,
            target_weight_kg=85,
            activity_level=ActivityLevel.VERY_ACTIVE,
            fitness_goal=FitnessGoal.WEIGHT_LOSS,
        )
    )
    # BMR = 1000 + 1156.25 − 125 + 5 = 2036.25; TDEE × 1.725 = 3512.5; 20 % = 702 → cap 500
    assert result.tdee_kcal == 3513
    assert result.calorie_target_kcal == 3010  # 3012.5 → 3010


def test_deficit_is_limited_by_minimum_intake() -> None:
    result = analyse_body(
        person(
            age=22,
            gender=Gender.FEMALE,
            height_cm=150,
            weight_kg=45,
            target_weight_kg=43,
            activity_level=ActivityLevel.SEDENTARY,
            fitness_goal=FitnessGoal.WEIGHT_LOSS,
        )
    )
    # TDEE 1339.8; a 20 % deficit would give 1071.8, below the 1,200 kcal minimum.
    assert result.calorie_target_kcal == 1200
    assert "intake_floor" in advisory_codes(result)


def test_no_deficit_when_maintenance_is_already_below_minimum() -> None:
    result = analyse_body(
        person(
            age=70,
            gender=Gender.FEMALE,
            height_cm=145,
            weight_kg=45,
            target_weight_kg=42,
            activity_level=ActivityLevel.SEDENTARY,
            fitness_goal=FitnessGoal.WEIGHT_LOSS,
        )
    )
    # BMR 845.25, TDEE 1014.3: already under 1,200, so it is not reduced.
    assert result.calorie_target_kcal == 1010
    assert "intake_floor" in advisory_codes(result)


def test_no_deficit_for_underweight_user() -> None:
    result = analyse_body(
        person(
            age=20,
            gender=Gender.FEMALE,
            height_cm=165,
            weight_kg=48,
            target_weight_kg=45,
            fitness_goal=FitnessGoal.WEIGHT_LOSS,
        )
    )

    assert result.bmi.who_category is BmiCategory.UNDERWEIGHT
    assert result.calorie_adjustment_kcal == pytest.approx(0, abs=5)
    assert {"underweight_no_deficit", "target_below_healthy_range"} <= advisory_codes(result)


def test_weight_gain_surplus_and_time_to_target() -> None:
    result = analyse_body(
        person(
            age=20,
            height_cm=170,
            weight_kg=55,
            target_weight_kg=62,
            activity_level=ActivityLevel.LIGHTLY_ACTIVE,
            fitness_goal=FitnessGoal.WEIGHT_GAIN,
        )
    )
    # BMR 1517.5; TDEE 2086.6; +15 % = 313.0 → 2399.5 → 2400
    assert result.calorie_target_kcal == 2400
    assert result.macros.protein_g == 88  # 1.6 g/kg × 55 kg
    assert result.expected_weekly_change_kg == pytest.approx(0.28, abs=0.005)
    assert result.weeks_to_target == 25  # 7 kg ÷ 0.285 kg/week


def test_muscle_building_surplus_is_capped_at_300_kcal() -> None:
    result = analyse_body(
        person(
            height_cm=180,
            weight_kg=80,
            target_weight_kg=84,
            activity_level=ActivityLevel.VERY_ACTIVE,
            fitness_goal=FitnessGoal.MUSCLE_BUILDING,
        )
    )
    # BMR 1805; TDEE 3113.6; 10 % = 311 → capped at 300 → 3413.6 → 3410
    assert result.calorie_target_kcal == 3410
    assert result.macros.protein_g == 144  # 1.8 g/kg × 80 kg
    assert result.bmi.who_category is BmiCategory.NORMAL
    assert result.bmi.asian_indian_category is BmiCategory.OVERWEIGHT  # 24.7 ≥ 23


def test_active_maintenance_gets_more_protein() -> None:
    result = analyse_body(person(workout_days_per_week=4))
    assert result.macros.protein_g_per_kg == 1.4
    assert result.macros.protein_g == 98


def test_katch_mcardle_shown_only_with_body_fat() -> None:
    assert analyse_body(person()).bmr_katch_mcardle_kcal is None
    with_fat = analyse_body(person(weight_kg=80, target_weight_kg=80, body_fat_pct=20))
    assert with_fat.bmr_katch_mcardle_kcal == 1752
    assert "bmr_katch_mcardle" in {step.key for step in with_fat.steps}


def test_other_gender_uses_midpoint_and_explains_it() -> None:
    result = analyse_body(person(gender=Gender.OTHER))
    assert result.bmr_kcal == 1591  # 1590.75
    bmr_step = next(step for step in result.steps if step.key == "bmr")
    assert "midpoint" in bmr_step.explanation


# --- Safety rules ------------------------------------------------------------------


def test_minor_gets_maintenance_and_no_adult_bmi_category() -> None:
    result = analyse_body(
        person(
            age=16,
            height_cm=170,
            weight_kg=60,
            target_weight_kg=55,
            activity_level=ActivityLevel.LIGHTLY_ACTIVE,
            fitness_goal=FitnessGoal.WEIGHT_LOSS,
        )
    )
    # BMR = 600 + 1062.5 − 80 + 5 = 1587.5; TDEE × 1.375 = 2182.8 → 2180, no deficit
    assert result.conservative_mode is True
    assert result.calorie_target_kcal == 2180
    assert result.bmi.who_category is None
    assert result.bmi.asian_indian_category is None
    assert result.macros.protein_g_per_kg == 1.2  # capped from 1.8
    assert {"minor", "bmi_minor"} <= advisory_codes(result)


def test_pregnancy_gets_maintenance_and_pregnancy_protein() -> None:
    result = analyse_body(
        person(
            age=28,
            gender=Gender.FEMALE,
            height_cm=160,
            weight_kg=60,
            target_weight_kg=55,
            fitness_goal=FitnessGoal.WEIGHT_LOSS,
            is_pregnant_or_breastfeeding=True,
        )
    )
    # BMR = 600 + 1000 − 140 − 161 = 1299; TDEE × 1.55 = 2013.5 → 2010, no deficit
    assert result.conservative_mode is True
    assert result.calorie_target_kcal == 2010
    assert result.macros.protein_g_per_kg == 1.1
    assert "pregnancy" in advisory_codes(result)


def test_medical_condition_gets_maintenance_and_moderate_protein() -> None:
    result = analyse_body(
        person(fitness_goal=FitnessGoal.MUSCLE_BUILDING, has_medical_condition=True)
    )
    assert result.calorie_target_kcal == 2590  # maintenance, no surplus
    assert result.macros.protein_g_per_kg == 1.0
    assert "medical_condition" in advisory_codes(result)


def test_goal_and_target_weight_mismatch_is_flagged() -> None:
    result = analyse_body(person(target_weight_kg=75, fitness_goal=FitnessGoal.WEIGHT_LOSS))
    assert "goal_direction_mismatch" in advisory_codes(result)
    assert result.weeks_to_target is None


def test_low_carbohydrate_split_lowers_fat_then_warns() -> None:
    # Called directly: the full engine rarely produces targets this low for this much protein.
    steps: list[body.CalculationStep] = []
    advisories: list[body.Advisory] = []
    data = person(
        weight_kg=95, target_weight_kg=95, height_cm=195, fitness_goal=FitnessGoal.MUSCLE_BUILDING
    )

    macros = body._macro_targets(data, 1400, calculate_bmi(95, 195), steps, advisories)

    # Protein 1.8 × 95 = 171 g (684 kcal). With 25 % fat (39 g) carbs would be 91 g, so fat
    # drops to 20 % (31 g); carbs are then (1400 − 684 − 279) / 4 = 109 g, still under 130 g.
    assert macros.protein_g == 171
    assert macros.fat_g == 31
    assert macros.carbs_g == 109
    assert "low_carbohydrate" in {advisory.code for advisory in advisories}


def test_calorie_target_formula_states_the_rounding() -> None:
    step = next(s for s in analyse_body(person()).steps if s.key == "calorie_target")

    assert step.formula == "2,594 + 0 (maintenance), rounded to the nearest 10 = 2,590"


def test_no_dietary_advisories_without_dietary_details() -> None:
    codes = advisory_codes(analyse_body(person(diet_preference=DietPreference.VEGETARIAN)))

    assert not codes & {"vegan_b12", "dairy_free_calcium", "allergies"}


def test_vegan_diet_gets_b12_and_calcium_notes() -> None:
    codes = advisory_codes(analyse_body(person(diet_preference=DietPreference.VEGAN)))

    assert {"vegan_b12", "dairy_free_calcium"} <= codes
    assert "allergies" not in codes


def test_milk_allergy_gets_calcium_and_label_notes() -> None:
    result = analyse_body(person(allergies=frozenset({Allergen.MILK, Allergen.PEANUT})))

    assert {"dairy_free_calcium", "allergies"} <= advisory_codes(result)
    assert "vegan_b12" not in advisory_codes(result)


def test_dietary_details_do_not_change_the_numbers() -> None:
    plain = analyse_body(person())
    vegan = analyse_body(
        person(diet_preference=DietPreference.VEGAN, allergies=frozenset({Allergen.SOY}))
    )

    assert (vegan.calorie_target_kcal, vegan.macros) == (plain.calorie_target_kcal, plain.macros)


def test_every_result_is_labelled_as_an_estimate() -> None:
    result = analyse_body(person())
    assert "estimate" in advisory_codes(result)
    assert "bmi_limitations" in advisory_codes(result)
    assert result.references


def test_macro_energy_adds_up_to_target() -> None:
    result = analyse_body(person(fitness_goal=FitnessGoal.WEIGHT_GAIN))
    m = result.macros
    energy = m.protein_g * 4 + m.carbs_g * 4 + m.fat_g * 9
    assert energy == pytest.approx(result.calorie_target_kcal, abs=8)  # rounding only


@pytest.mark.parametrize(
    "overrides",
    [{"age": 12}, {"height_cm": 90}, {"weight_kg": 400}, {"body_fat_pct": 80}],
)
def test_out_of_range_input_is_rejected(overrides: dict) -> None:
    with pytest.raises(InvalidBodyDataError):
        analyse_body(person(**overrides))
