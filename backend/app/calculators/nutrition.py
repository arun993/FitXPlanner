"""Deterministic nutrition and cost maths.

Every nutrient value in FitPlanner comes from stored composition data (per 100 g)
multiplied by a quantity in grams. Nothing here is estimated by a language model.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, fields

from app.core.enums import DIET_RANK, DietPreference

# A custom food's stated calories may differ from the Atwater estimate (label rounding, fibre
# counted inside carbohydrate, sugar alcohols), but not by more than the larger of these.
ENERGY_TOLERANCE_FRACTION = 0.2
ENERGY_TOLERANCE_KCAL = 25.0


@dataclass(frozen=True, slots=True)
class Nutrients:
    """Absolute amounts for a quantity of food (or per 100 g when used as composition)."""

    kcal: float = 0.0
    protein_g: float = 0.0
    carbs_g: float = 0.0
    fat_g: float = 0.0
    fibre_g: float = 0.0

    def __add__(self, other: Nutrients) -> Nutrients:
        return Nutrients(
            *(getattr(self, f.name) + getattr(other, f.name) for f in fields(Nutrients))
        )

    def scaled(self, factor: float) -> Nutrients:
        return Nutrients(*(getattr(self, f.name) * factor for f in fields(Nutrients)))

    def rounded(self) -> Nutrients:
        """kcal to 1 decimal, grams to 2 decimals (the precision stored in the database)."""
        return Nutrients(
            kcal=round(self.kcal, 1),
            protein_g=round(self.protein_g, 2),
            carbs_g=round(self.carbs_g, 2),
            fat_g=round(self.fat_g, 2),
            fibre_g=round(self.fibre_g, 2),
        )


@dataclass(frozen=True, slots=True)
class Ingredient:
    per_100g: Nutrients
    quantity_g: float
    cost_inr: float | None = None  # cost of quantity_g, if a price is known


@dataclass(frozen=True, slots=True)
class RecipeComposition:
    per_100g: Nutrients
    total: Nutrients
    total_cost_inr: float | None  # None when any ingredient has no price
    cost_per_100g_inr: float | None


def nutrients_for(per_100g: Nutrients, quantity_g: float) -> Nutrients:
    """Nutrients in `quantity_g` grams of a food with the given per-100 g composition."""
    if quantity_g < 0:
        raise ValueError("quantity_g must not be negative")
    return per_100g.scaled(quantity_g / 100)


def total_nutrients(items: Iterable[Nutrients]) -> Nutrients:
    total = Nutrients()
    for item in items:
        total = total + item
    return total


def cost_for(
    quantity_g: float, price_inr: float | None, price_quantity_g: float | None
) -> float | None:
    """Estimated cost of `quantity_g` when `price_inr` buys `price_quantity_g` grams."""
    if price_inr is None or price_quantity_g is None:
        return None
    if price_quantity_g <= 0:
        raise ValueError("price_quantity_g must be positive")
    return price_inr * quantity_g / price_quantity_g


def recipe_composition(
    ingredients: Iterable[Ingredient], total_yield_g: float
) -> RecipeComposition:
    """Composition of a cooked dish per 100 g of the finished weight.

    Cooking changes water content, not (to a first approximation) the nutrients, so the
    dish's nutrients are the sum of its raw ingredients spread over its cooked weight.
    Example: 100 g raw rice (≈ 350 kcal) cooks to about 300 g, i.e. ≈ 117 kcal per 100 g.
    """
    if total_yield_g <= 0:
        raise ValueError("total_yield_g must be positive")
    ingredient_list = list(ingredients)
    if not ingredient_list:
        raise ValueError("a recipe needs at least one ingredient")

    total = total_nutrients(nutrients_for(i.per_100g, i.quantity_g) for i in ingredient_list)
    costs = [i.cost_inr for i in ingredient_list]
    total_cost = None if any(c is None for c in costs) else sum(c for c in costs if c is not None)

    factor = 100 / total_yield_g
    return RecipeComposition(
        per_100g=total.scaled(factor),
        total=total,
        total_cost_inr=total_cost,
        cost_per_100g_inr=None if total_cost is None else total_cost * factor,
    )


def raw_ingredient_quantity(
    dish_quantity_g: float, ingredient_quantity_g: float, total_yield_g: float
) -> float:
    """Raw grams of one ingredient needed for `dish_quantity_g` of the cooked dish.

    Used by the grocery planner: 600 g of cooked rice from a recipe of 100 g raw rice
    yielding 300 g needs 200 g of raw rice.
    """
    if total_yield_g <= 0:
        raise ValueError("total_yield_g must be positive")
    return ingredient_quantity_g * dish_quantity_g / total_yield_g


def energy_from_macros(
    protein_g: float, carbs_g: float, fat_g: float, fibre_g: float = 0.0
) -> float:
    """Atwater general factors: 4 kcal/g protein and carbohydrate, 9 kcal/g fat, 2 kcal/g fibre.

    Used to sanity-check user-entered custom foods against their stated calories.
    """
    return 4 * protein_g + 4 * carbs_g + 9 * fat_g + 2 * fibre_g


def energy_matches_macros(
    kcal: float, protein_g: float, carbs_g: float, fat_g: float, fibre_g: float = 0.0
) -> bool:
    """True when stated calories agree with the macronutrients (see the tolerances above)."""
    expected = energy_from_macros(protein_g, carbs_g, fat_g, fibre_g)
    allowed = max(ENERGY_TOLERANCE_KCAL, ENERGY_TOLERANCE_FRACTION * expected)
    return abs(kcal - expected) <= allowed


def amount_for(per_100g: float | None, quantity_g: float) -> float | None:
    """`quantity_g` grams of a nutrient listed per 100 g; None stays None (not listed)."""
    if quantity_g < 0:
        raise ValueError("quantity_g must not be negative")
    return None if per_100g is None else per_100g * quantity_g / 100


def recipe_amount_per_100g(
    ingredients: Iterable[tuple[float | None, float]], total_yield_g: float
) -> float | None:
    """Per 100 g of a dish, one nutrient from (per-100 g value, grams) pairs.

    None when any ingredient does not list the nutrient: a partial sum would understate it.
    """
    if total_yield_g <= 0:
        raise ValueError("total_yield_g must be positive")
    total = 0.0
    for per_100g, quantity_g in ingredients:
        amount = amount_for(per_100g, quantity_g)
        if amount is None:
            return None
        total += amount
    return total * 100 / total_yield_g


def strictest_diet(diet_classes: Iterable[DietPreference]) -> DietPreference:
    """The diet class of a dish: the highest-ranked class among its ingredients
    (vegan < vegetarian < eggetarian < non-vegetarian).

    Dal (vegan) with ghee (vegetarian) is vegetarian; add egg and it is eggetarian.
    """
    return max(diet_classes, key=DIET_RANK.__getitem__, default=DietPreference.VEGAN)
