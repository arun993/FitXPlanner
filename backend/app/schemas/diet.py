"""Request and response bodies for /diet (generated daily diet plans)."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator

from app.core.enums import DietPreference, FitnessGoal, MealType, PlanStatus
from app.schemas.food import FoodSummary

MAX_SEED = 2**31 - 1


class GeneratePlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    seed: int | None = Field(
        default=None,
        ge=0,
        le=MAX_SEED,
        description="The same seed and profile give the same plan; leave it out for a new one",
    )


class PlanNutrients(BaseModel):
    kcal: float
    protein_g: float
    carbs_g: float
    fat_g: float
    fibre_g: float


class PlanTargets(PlanNutrients):
    """What the plan was generated for (a snapshot: later profile edits do not change it)."""

    daily_budget_inr: float
    diet_preference: DietPreference
    fitness_goal: FitnessGoal


class PlanItemResponse(BaseModel):
    id: int
    food: FoodSummary
    quantity_g: float
    nutrients: PlanNutrients
    # Estimated cost of this quantity, and per 100 g so a client can recalculate while
    # the user edits quantities. None when the food has no price.
    cost_inr: float | None
    cost_per_100g_inr: float | None
    warnings: list[str] = Field(description="For example an allergen the user listed")


class MealResponse(BaseModel):
    id: int
    meal_type: MealType
    name: str
    template_key: str | None
    target_kcal: float
    items: list[PlanItemResponse]
    totals: PlanNutrients
    cost_inr: float


class PlanCost(BaseModel):
    is_estimate: Literal[True] = True
    total_inr: float = Field(description="Sum of the priced foods")
    daily_budget_inr: float
    basis: str
    unpriced_food_ids: list[int]


class PlanWarning(BaseModel):
    code: str
    severity: Literal["info", "caution"]
    message: str


class DietPlanResponse(BaseModel):
    id: int
    name: str
    status: PlanStatus
    is_active: bool
    created_at: datetime
    updated_at: datetime
    generation_seed: int | None
    targets: PlanTargets
    meals: list[MealResponse]
    totals: PlanNutrients
    cost: PlanCost
    warnings: list[PlanWarning]
    targets_outdated: bool = Field(
        description="True when the profile's current targets differ from this plan's"
    )


class DietPlanSummary(BaseModel):
    id: int
    name: str
    status: PlanStatus
    is_active: bool
    created_at: datetime
    meal_count: int
    totals: PlanNutrients
    cost_inr: float
    targets: PlanTargets


class DietPlanPage(BaseModel):
    items: list[DietPlanSummary]
    total: int
    limit: int
    offset: int


class PlanItemUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    food_id: int = Field(ge=1)
    quantity_g: float = Field(ge=1, le=2000)

    @field_validator("quantity_g")
    @classmethod
    def _one_decimal(cls, value: float) -> float:
        return round(value, 1)


class MealUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    meal_type: MealType
    items: list[PlanItemUpdate] = Field(min_length=1, max_length=15)


class DietPlanUpdate(BaseModel):
    """PUT /diet/{id}: the whole plan as the user wants it (name, quantities, saved state).

    The meals must be the plan's own meals; their foods and grams are replaced.
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=120)
    status: PlanStatus
    is_active: bool = Field(description="The plan you follow now; at most one per account")
    meals: list[MealUpdate] = Field(min_length=1, max_length=5)

    @field_validator("meals")
    @classmethod
    def _one_entry_per_meal(cls, meals: list[MealUpdate]) -> list[MealUpdate]:
        if len({meal.meal_type for meal in meals}) != len(meals):
            raise ValueError("Each meal can be listed once")
        return meals

    @field_validator("is_active")
    @classmethod
    def _only_saved_plans_are_current(cls, is_active: bool, info: ValidationInfo) -> bool:
        if is_active and info.data.get("status") == PlanStatus.DRAFT:
            raise ValueError("Save the plan before making it your current plan")
        return is_active


# --- Replacing a meal or a food --------------------------------------------------------


class PlanChange(BaseModel):
    """How an option differs from what the plan has now (positive means more)."""

    kcal: float
    protein_g: float
    cost_inr: float | None = Field(description="None when a price is missing")


class OptionItem(BaseModel):
    food: FoodSummary
    quantity_g: float
    nutrients: PlanNutrients
    cost_inr: float | None


class MealOption(BaseModel):
    template_key: str | None
    name: str
    items: list[OptionItem]
    totals: PlanNutrients
    cost_inr: float
    change: PlanChange


class MealOptionsResponse(BaseModel):
    meal_type: MealType
    target_kcal: float
    current: MealOption
    options: list[MealOption] = Field(description="Best fit for the rest of the day first")


class ReplaceMealRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    meal_type: MealType
    template_key: str = Field(min_length=1, max_length=60)


class FoodAlternative(OptionItem):
    change: PlanChange


class FoodAlternativesResponse(BaseModel):
    item_id: int
    match_by: Literal["protein", "kcal", "weight"] = Field(
        description="What the substitutes keep: the protein, the energy or the weight"
    )
    current: FoodAlternative
    alternatives: list[FoodAlternative] = Field(description="Cheapest first")


class ReplaceFoodRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    food_id: int = Field(ge=1)
    quantity_g: float | None = Field(
        default=None, ge=1, le=2000, description="Leave out to use the matched portion"
    )
