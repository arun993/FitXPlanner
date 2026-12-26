"""Request and response bodies for /profile (the onboarding data)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator

from app.core.enums import (
    ActivityLevel,
    Allergen,
    DailyActivity,
    DietPreference,
    ExperienceLevel,
    FitnessGoal,
    Gender,
)

# Decimal places stored by the database columns (see app/models/user.py).
_DECIMALS = {
    "height_cm": 1,
    "current_weight_kg": 2,
    "target_weight_kg": 2,
    "body_fat_pct": 1,
    "daily_budget_inr": 2,
}


class ProfileData(BaseModel):
    """Fields shared by requests and responses. Ranges match the database CHECK constraints."""

    model_config = ConfigDict(extra="forbid")

    # Physical
    age: int = Field(ge=13, le=100)
    gender: Gender
    height_cm: float = Field(ge=100, le=250)
    current_weight_kg: float = Field(ge=25, le=300)
    body_fat_pct: float | None = Field(default=None, ge=3, le=70)

    # Lifestyle
    activity_level: ActivityLevel
    daily_activity: DailyActivity
    workout_days_per_week: int = Field(ge=0, le=7)
    workout_experience: ExperienceLevel

    # Goal (declared before the target weight, which is checked against it)
    fitness_goal: FitnessGoal
    target_weight_kg: float = Field(ge=25, le=300)

    # Diet and budget
    diet_preference: DietPreference
    daily_budget_inr: float = Field(gt=0, le=10_000, description="Estimated food budget per day")
    meals_per_day: int = Field(ge=3, le=5)

    # Safety flags: targets stay at maintenance and a "consult a professional" note is shown.
    is_pregnant_or_breastfeeding: bool = False
    has_medical_condition: bool = False


class ProfileUpdate(ProfileData):
    """PUT /profile replaces the whole profile, including allergies and food preferences."""

    allergies: list[Allergen] = Field(default_factory=list, max_length=len(Allergen))
    preferred_food_ids: list[int] = Field(default_factory=list, max_length=50)
    disliked_food_ids: list[int] = Field(default_factory=list, max_length=50)

    @field_validator(*_DECIMALS)
    @classmethod
    def _round_to_stored_precision(cls, value: float | None, info: ValidationInfo) -> float | None:
        return None if value is None else round(value, _DECIMALS[info.field_name or ""])

    @field_validator("target_weight_kg")
    @classmethod
    def _target_matches_goal(cls, target: float, info: ValidationInfo) -> float:
        current = info.data.get("current_weight_kg")
        goal = info.data.get("fitness_goal")
        if current is None or goal is None:
            return target  # those fields already failed validation
        if goal == FitnessGoal.WEIGHT_LOSS and target >= current:
            raise ValueError("For weight loss, the target must be below your current weight")
        if goal == FitnessGoal.WEIGHT_GAIN and target <= current:
            raise ValueError("For weight gain, the target must be above your current weight")
        return target

    @field_validator("allergies", "preferred_food_ids")
    @classmethod
    def _deduplicate(cls, values: list) -> list:
        return list(dict.fromkeys(values))

    @field_validator("disliked_food_ids")
    @classmethod
    def _not_also_preferred(cls, values: list[int], info: ValidationInfo) -> list[int]:
        unique = list(dict.fromkeys(values))
        if set(unique) & set(info.data.get("preferred_food_ids", [])):
            raise ValueError("A food cannot be both preferred and disliked")
        return unique


class FoodRef(BaseModel):
    id: int
    name: str


class ProfileResponse(ProfileData):
    allergies: list[Allergen]
    preferred_foods: list[FoodRef]
    disliked_foods: list[FoodRef]
    updated_at: datetime
