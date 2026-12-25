"""Request and response bodies for /diary (the daily food diary)."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.enums import MealType
from app.schemas.common import LocalDate
from app.schemas.diet import PlanNutrients
from app.schemas.food import FoodSummary

# Same limits as the food_diary table's CHECK constraint.
MIN_ENTRY_G = 1
MAX_ENTRY_G = 5000


class _Quantity(BaseModel):
    quantity_g: float = Field(ge=MIN_ENTRY_G, le=MAX_ENTRY_G, description="Grams (or ml) eaten")

    @field_validator("quantity_g")
    @classmethod
    def _stored_precision(cls, value: float) -> float:
        return round(value, 1)


class DiaryEntryCreate(_Quantity):
    model_config = ConfigDict(extra="forbid")

    entry_date: LocalDate
    meal_type: MealType
    food_id: int = Field(ge=1)


class DiaryEntryUpdate(_Quantity):
    """Change the grams or move the entry to another meal of the same day."""

    model_config = ConfigDict(extra="forbid")

    meal_type: MealType


class CopyPlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entry_date: LocalDate
    meal_type: MealType | None = Field(
        default=None, description="One meal of your saved plan; leave it out for every meal"
    )


class DiaryEntryResponse(BaseModel):
    id: int
    entry_date: date
    meal_type: MealType
    food: FoodSummary
    quantity_g: float
    nutrients: PlanNutrients = Field(
        description="Worked out from the food's values when the entry was saved"
    )
    warnings: list[str] = Field(description="For example an allergen you listed")
    created_at: datetime
    updated_at: datetime


class DiaryTargets(BaseModel):
    """Your current targets from the body analysis (past days use them too)."""

    kcal: float
    protein_g: float
    carbs_g: float
    fat_g: float
    fibre_g: float


class DiaryMeal(BaseModel):
    meal_type: MealType
    totals: PlanNutrients
    entries: list[DiaryEntryResponse]


class DiaryDay(BaseModel):
    date: date
    targets: DiaryTargets | None = Field(description="None until the profile is set up")
    totals: PlanNutrients
    remaining_kcal: float | None = Field(description="Negative when over the target")
    meals: list[DiaryMeal] = Field(
        description="Your profile's meals, plus any other meal with entries, in day order"
    )
    entry_count: int


class CopyPlanResponse(BaseModel):
    added: int
    day: DiaryDay


class DiaryDayTotal(BaseModel):
    date: date
    totals: PlanNutrients
    entry_count: int


class DiarySummary(BaseModel):
    start: date
    end: date
    targets: DiaryTargets | None
    days: list[DiaryDayTotal] = Field(description="Every day from start to end, oldest first")
    logged_days: int
    averages: PlanNutrients | None = Field(description="Per logged day; None without any")
