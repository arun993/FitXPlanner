"""Request and response bodies for /foods (search, custom foods, recipes) and the food
calculator. Ranges match the database CHECK constraints on food_items (app/models/food.py).
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator

from app.calculators.nutrition import energy_from_macros, energy_matches_macros
from app.core.enums import Allergen, DietPreference, FoodKind, MealRole, PreparationState


def _round(value: float | None, digits: int) -> float | None:
    return None if value is None else round(value, digits)


def _unique(values: list) -> list:
    return list(dict.fromkeys(values))


# --- Responses ---------------------------------------------------------------------------


class CategoryResponse(BaseModel):
    id: int
    slug: str
    name: str
    description: str | None


class CategoryRef(BaseModel):
    id: int
    slug: str
    name: str


class NutrientsPer100g(BaseModel):
    """Composition per 100 g of edible portion. Optional values are None when the source
    table does not list them."""

    kcal: float
    protein_g: float
    carbs_g: float
    fat_g: float
    fibre_g: float
    sugar_g: float | None = None
    sodium_mg: float | None = None
    calcium_mg: float | None = None
    iron_mg: float | None = None


class CostEstimate(BaseModel):
    """An estimated cost. Prices are editable estimates, never live market prices."""

    is_estimate: Literal[True] = True
    basis: str = Field(description="Where the estimate comes from")
    per_100g_inr: float
    per_serving_inr: float
    # The stored price (e.g. ₹70 buys 1030 g, "1 litre"); None for dishes, whose cost is
    # the sum of their ingredients.
    price_inr: float | None = None
    price_quantity_g: float | None = None
    price_unit_label: str | None = None
    is_your_price: bool = Field(default=False, description="True when your own price is used")


class FoodSummary(BaseModel):
    id: int
    name: str
    category: CategoryRef
    kind: FoodKind
    diet_class: DietPreference
    preparation: PreparationState
    meal_role: MealRole
    serving_unit: str
    serving_size_g: float
    per_100g: NutrientsPer100g
    allergens: list[Allergen]
    source: str
    is_common: bool
    is_own: bool = Field(description="True for your own custom foods and recipes")


class RecipeIngredientResponse(BaseModel):
    food_id: int
    name: str
    quantity_g: float


class RecipeResponse(BaseModel):
    total_yield_g: float
    servings: int
    instructions: str | None
    ingredients: list[RecipeIngredientResponse]


class FoodDetail(FoodSummary):
    aliases: list[str]
    source_ref: str | None
    notes: str | None
    cost: CostEstimate | None
    recipe: RecipeResponse | None


class FoodPage(BaseModel):
    items: list[FoodSummary]
    total: int
    limit: int
    offset: int


# --- Custom foods ------------------------------------------------------------------------


class NutrientsInput(BaseModel):
    """Per 100 g (use 100 ml for drinks), as printed on most Indian food labels.

    Calories come after the macronutrients so they can be checked against them.
    """

    model_config = ConfigDict(extra="forbid")

    protein_g: float = Field(ge=0, le=100)
    carbs_g: float = Field(ge=0, le=100)
    fat_g: float = Field(ge=0, le=100)
    fibre_g: float = Field(default=0, ge=0, le=100)
    sugar_g: float | None = Field(default=None, ge=0, le=100)
    sodium_mg: float | None = Field(default=None, ge=0, le=100_000)
    calcium_mg: float | None = Field(default=None, ge=0, le=100_000)
    iron_mg: float | None = Field(default=None, ge=0, le=1_000)
    kcal: float = Field(ge=0, le=900)

    @field_validator("protein_g", "carbs_g", "fat_g", "fibre_g", "sugar_g", "iron_mg")
    @classmethod
    def _two_decimals(cls, value: float | None) -> float | None:
        return _round(value, 2)

    @field_validator("sodium_mg", "calcium_mg")
    @classmethod
    def _one_decimal(cls, value: float | None) -> float | None:
        return _round(value, 1)

    @field_validator("fat_g")
    @classmethod
    def _macros_fit_in_100g(cls, fat: float, info: ValidationInfo) -> float:
        protein, carbs = info.data.get("protein_g"), info.data.get("carbs_g")
        # 1 g of slack for label rounding, as in the database check.
        if protein is not None and carbs is not None and protein + carbs + fat > 101:
            raise ValueError("Protein, carbohydrate and fat cannot add up to more than 100 g")
        return fat

    @field_validator("sugar_g")
    @classmethod
    def _sugar_within_carbs(cls, sugar: float | None, info: ValidationInfo) -> float | None:
        carbs = info.data.get("carbs_g")
        if sugar is not None and carbs is not None and sugar > carbs:
            raise ValueError("Sugar is part of carbohydrate, so it cannot be more than it")
        return sugar

    @field_validator("kcal")
    @classmethod
    def _energy_matches(cls, kcal: float, info: ValidationInfo) -> float:
        kcal = round(kcal, 1)
        parts = [info.data.get(name) for name in ("protein_g", "carbs_g", "fat_g", "fibre_g")]
        if any(part is None for part in parts):
            return kcal  # a macronutrient already failed validation
        protein, carbs, fat, fibre = (float(part or 0) for part in parts)
        if not energy_matches_macros(kcal, protein, carbs, fat, fibre):
            expected = energy_from_macros(protein, carbs, fat, fibre)
            raise ValueError(
                f"Calories do not match the macronutrients: 4 × protein + 4 × carbohydrate "
                f"+ 9 × fat + 2 × fibre = {expected:.0f} kcal. Check the label."
            )
        return kcal


class CustomFoodInput(BaseModel):
    """POST /foods/custom and PUT /foods/custom/{id} (a full replacement)."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=2, max_length=150)
    category_slug: str = Field(min_length=1, max_length=60)
    diet_class: DietPreference
    preparation: PreparationState = PreparationState.PACKAGED
    meal_role: MealRole = MealRole.OTHER
    serving_unit: str = Field(default="g", min_length=1, max_length=30)
    serving_size_g: float = Field(ge=0.1, le=2000)
    per_100g: NutrientsInput
    allergens: list[Allergen] = Field(default_factory=list, max_length=len(Allergen))
    # Optional price estimate: price_inr buys price_quantity_g grams.
    price_inr: float | None = Field(default=None, ge=0, le=100_000)
    price_quantity_g: float | None = Field(default=None, ge=0.1, le=100_000, validate_default=True)
    price_unit_label: str | None = Field(default=None, max_length=40)
    source_ref: str | None = Field(
        default=None,
        max_length=100,
        description="Where the values come from, for example 'Pack label, brand name'",
    )
    notes: str | None = Field(default=None, max_length=300)

    @field_validator("serving_size_g", "price_quantity_g")
    @classmethod
    def _one_decimal(cls, value: float | None) -> float | None:
        return _round(value, 1)

    @field_validator("price_inr")
    @classmethod
    def _paise(cls, value: float | None) -> float | None:
        return _round(value, 2)

    @field_validator("price_quantity_g")
    @classmethod
    def _price_pair(cls, quantity: float | None, info: ValidationInfo) -> float | None:
        if "price_inr" not in info.data:
            return quantity  # the price already failed validation
        if (info.data["price_inr"] is None) != (quantity is None):
            raise ValueError("Enter both the price and the quantity it buys, or neither")
        return quantity

    @field_validator("allergens")
    @classmethod
    def _deduplicate(cls, values: list[Allergen]) -> list[Allergen]:
        return _unique(values)

    @field_validator("price_unit_label", "source_ref", "notes")
    @classmethod
    def _blank_is_none(cls, value: str | None) -> str | None:
        return value or None


# --- Recipes -----------------------------------------------------------------------------


class RecipeIngredientInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    food_id: int = Field(ge=1)
    quantity_g: float = Field(ge=0.1, le=10_000, description="Raw (as used) weight in grams")

    @field_validator("quantity_g")
    @classmethod
    def _one_decimal(cls, value: float) -> float:
        return round(value, 1)


class RecipeInput(BaseModel):
    """POST /foods/recipes and PUT /foods/recipes/{id}. Nutrition is computed from the
    ingredients and the cooked weight; it is never entered."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=2, max_length=150)
    category_slug: str = Field(default="cooked-dishes", min_length=1, max_length=60)
    meal_role: MealRole = MealRole.MIXED_DISH
    ingredients: list[RecipeIngredientInput] = Field(min_length=1, max_length=30)
    total_yield_g: float = Field(
        ge=1, le=50_000, description="Weight of the finished dish in grams, after cooking"
    )
    servings: int = Field(default=1, ge=1, le=50)
    instructions: str | None = Field(default=None, max_length=5000)

    @field_validator("ingredients")
    @classmethod
    def _no_repeats(cls, items: list[RecipeIngredientInput]) -> list[RecipeIngredientInput]:
        if len({item.food_id for item in items}) != len(items):
            raise ValueError("Each food can be listed once; add the quantities together")
        return items

    @field_validator("total_yield_g")
    @classmethod
    def _one_decimal(cls, value: float) -> float:
        return round(value, 1)

    @field_validator("servings")
    @classmethod
    def _at_least_a_gram_each(cls, servings: int, info: ValidationInfo) -> int:
        total = info.data.get("total_yield_g")
        if total is not None and servings > total:
            raise ValueError("Each serving must weigh at least 1 g")
        return servings

    @field_validator("instructions")
    @classmethod
    def _blank_is_none(cls, value: str | None) -> str | None:
        return value or None


# --- Food calculator ---------------------------------------------------------------------


class FoodQuantity(BaseModel):
    model_config = ConfigDict(extra="forbid")

    food_id: int = Field(ge=1)
    quantity_g: float | None = Field(default=None, gt=0, le=5000)
    servings: float | None = Field(default=None, gt=0, le=50, validate_default=True)

    @field_validator("servings")
    @classmethod
    def _exactly_one_amount(cls, servings: float | None, info: ValidationInfo) -> float | None:
        if "quantity_g" not in info.data:
            return servings  # the grams already failed validation
        if (info.data["quantity_g"] is None) == (servings is None):
            raise ValueError("Give either grams or servings")
        return servings


class FoodCalculationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[FoodQuantity] = Field(min_length=1, max_length=20)


class NutrientAmounts(BaseModel):
    kcal: float
    protein_g: float
    carbs_g: float
    fat_g: float
    fibre_g: float
    sugar_g: float | None
    sodium_mg: float | None
    calcium_mg: float | None
    iron_mg: float | None


class ItemCost(BaseModel):
    is_estimate: Literal[True] = True
    inr: float
    basis: str


class CalculatedFood(BaseModel):
    food: FoodSummary
    source_ref: str | None
    notes: str | None
    quantity_g: float
    servings: float
    nutrients: NutrientAmounts
    cost: ItemCost | None


class FoodCalculationResponse(BaseModel):
    items: list[CalculatedFood]
    total: NutrientAmounts
    incomplete_nutrients: list[str] = Field(
        description="Optional nutrients that at least one food does not list; their totals "
        "add up only the foods that do"
    )
    total_cost_inr: float | None = Field(description="Sum of the priced foods; an estimate")
    unpriced_food_ids: list[int]


# --- Value for money -------------------------------------------------------------------


class FoodValueItem(BaseModel):
    food: FoodSummary
    cost_per_100g_inr: float
    per_rupee: float = Field(description="Grams of protein, or kcal, per ₹1")
    is_your_price: bool


class FoodValuePage(BaseModel):
    metric: Literal["protein", "kcal"]
    items: list[FoodValueItem]
    note: str


# --- Your prices -----------------------------------------------------------------------


class PriceInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    price_inr: float = Field(ge=0, le=100_000)
    price_quantity_g: float = Field(ge=1, le=100_000, description="Grams (or ml) it buys")

    @field_validator("price_inr")
    @classmethod
    def _paise(cls, value: float) -> float:
        return round(value, 2)

    @field_validator("price_quantity_g")
    @classmethod
    def _one_decimal(cls, value: float) -> float:
        return round(value, 1)


class DefaultPrice(BaseModel):
    price_inr: float
    price_quantity_g: float
    price_unit_label: str | None
    per_100g_inr: float


class UserPriceResponse(BaseModel):
    food: FoodSummary
    price_inr: float
    price_quantity_g: float
    per_100g_inr: float
    default: DefaultPrice | None = Field(description="FitPlanner's estimate, for comparison")
    updated_at: datetime
