"""Request and response bodies for /calculator/body-analysis."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.core.enums import ActivityLevel, Allergen, DietPreference, FitnessGoal, Gender

BmiCategory = Literal["underweight", "normal", "overweight", "obese"]


class BodyAnalysisRequest(BaseModel):
    """Values to analyse. Field names and ranges match the profile (PUT /profile)."""

    model_config = ConfigDict(extra="forbid")

    age: int = Field(ge=13, le=100)
    gender: Gender
    height_cm: float = Field(ge=100, le=250)
    current_weight_kg: float = Field(ge=25, le=300)
    target_weight_kg: float = Field(ge=25, le=300)
    activity_level: ActivityLevel
    fitness_goal: FitnessGoal
    body_fat_pct: float | None = Field(default=None, ge=3, le=70)
    workout_days_per_week: int = Field(default=0, ge=0, le=7)
    is_pregnant_or_breastfeeding: bool = False
    has_medical_condition: bool = False
    # Optional: they add dietary notes but do not change any number.
    diet_preference: DietPreference | None = None
    allergies: list[Allergen] = Field(default_factory=list, max_length=len(Allergen))


class _FromEngine(BaseModel):
    # The engine returns frozen dataclasses; read them by attribute.
    model_config = ConfigDict(from_attributes=True)


class BmiOut(_FromEngine):
    value: float
    who_category: BmiCategory | None = Field(description="Null under 18: adult ranges do not apply")
    asian_indian_category: BmiCategory | None
    healthy_weight_min_kg: float = Field(description="Weight at BMI 18.5 for this height")
    healthy_weight_max_kg: float = Field(description="Weight at BMI 24.9 for this height")


class MacroTargetsOut(_FromEngine):
    protein_g: int
    carbs_g: int
    fat_g: int
    fibre_g: int
    protein_pct: int = Field(description="Share of the calorie target")
    carbs_pct: int
    fat_pct: int
    protein_g_per_kg: float
    protein_reference_weight_kg: float


class CalculationStepOut(_FromEngine):
    key: str
    label: str
    formula: str
    value: float
    unit: str
    explanation: str


class AdvisoryOut(_FromEngine):
    code: str
    severity: Literal["info", "caution", "important"]
    message: str


class BodyAnalysisResponse(_FromEngine):
    """Every figure is an estimate from population equations; see `advisories`."""

    bmi: BmiOut
    bmr_kcal: int = Field(description="Mifflin-St Jeor")
    bmr_katch_mcardle_kcal: int | None = Field(description="Only when body fat is known")
    activity_factor: float
    tdee_kcal: int = Field(description="Estimated maintenance calories")
    calorie_target_kcal: int
    calorie_adjustment_kcal: int = Field(description="Target minus maintenance")
    expected_weekly_change_kg: float
    weeks_to_target: int | None = Field(
        description="0 at the target; null when this calorie target does not move towards it"
    )
    conservative_mode: bool = Field(
        description="Maintenance only: under 18, pregnant or breastfeeding, or a medical condition"
    )
    macros: MacroTargetsOut
    steps: list[CalculationStepOut]
    advisories: list[AdvisoryOut]
    references: list[str]
