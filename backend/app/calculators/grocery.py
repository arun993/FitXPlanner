"""Weekly grocery lists: a plan's dishes expanded to raw ingredients, and quantities rounded
up to amounts that can be bought.

Pure functions on plain data (standard library and `app.core.enums` only).
"""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from app.core.enums import GroceryUnit

U = GroceryUnit
MAX_RECIPE_DEPTH = 10
DAYS_PER_WEEK = 7


@dataclass(frozen=True, slots=True)
class RecipeInfo:
    yield_g: float  # weight of the finished dish
    ingredients: tuple[tuple[int, float], ...]  # (food id, grams)


def expand(
    food_id: int, grams: float, recipes: Mapping[int, RecipeInfo], _depth: int = 0
) -> dict[int, float]:
    """Raw foods for `grams` of a food. A dish becomes its ingredients, scaled from its
    cooked weight (200 g of cooked rice made from 100 g of rice and yielding 300 g is
    66.7 g of rice), and so on for dishes inside dishes."""
    recipe = recipes.get(food_id)
    if recipe is None or recipe.yield_g <= 0 or _depth >= MAX_RECIPE_DEPTH:
        return {food_id: grams}
    totals: dict[int, float] = defaultdict(float)
    factor = grams / recipe.yield_g
    for ingredient_id, ingredient_g in recipe.ingredients:
        for raw_id, raw_g in expand(
            ingredient_id, ingredient_g * factor, recipes, _depth + 1
        ).items():
            totals[raw_id] += raw_g
    return dict(totals)


def weekly_needs(
    items: Iterable[tuple[int, float]],
    recipes: Mapping[int, RecipeInfo],
    days: int = DAYS_PER_WEEK,
) -> dict[int, float]:
    """Grams of each raw food for `days` days of a plan given as (food id, grams a day)."""
    totals: dict[int, float] = defaultdict(float)
    for food_id, grams in items:
        for raw_id, raw_g in expand(food_id, grams, recipes).items():
            totals[raw_id] += raw_g * days
    return dict(totals)


# --- Buying units --------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class BuyingUnit:
    """How a food is bought: by weight, by the litre, by the piece or by the pack."""

    kind: GroceryUnit  # GRAM (by weight), LITRE, PIECE or PACK
    grams_per_unit: float  # 1 for weight; 1,030 g in a litre of milk; 50 g an egg

    @property
    def units(self) -> tuple[GroceryUnit, ...]:
        """Units a quantity of this food can be given in."""
        if self.kind is U.GRAM:
            return (U.GRAM, U.KILOGRAM)
        if self.kind is U.LITRE:
            return (U.MILLILITRE, U.LITRE)
        return (self.kind,)


BY_WEIGHT = BuyingUnit(U.GRAM, 1.0)


def buying_unit(
    price_unit_label: str | None,
    price_quantity_g: float | None,
    serving_unit: str,
    serving_size_g: float,
) -> BuyingUnit:
    """From the food's price label ("1 litre", "1 egg", "1 loaf (400 g)") and serving."""
    label = (price_unit_label or "").lower()
    if "litre" in label and price_quantity_g:
        return BuyingUnit(U.LITRE, price_quantity_g)
    if label.startswith("1 egg") and price_quantity_g:
        return BuyingUnit(U.PIECE, price_quantity_g)
    if serving_unit == "egg" and serving_size_g > 0:
        return BuyingUnit(U.PIECE, serving_size_g)
    if (label.startswith("1 loaf") or "pack" in label) and price_quantity_g:
        return BuyingUnit(U.PACK, price_quantity_g)
    return BY_WEIGHT


def _steps(value: float, step: float) -> int:
    # Rounded first, so 200.0000001 g is 4 steps of 50 g, not 5.
    return math.ceil(round(value / step, 6))


def _round_up(value: float, step: float) -> float:
    return _steps(value, step) * step


def buy_quantity(grams: float, unit: BuyingUnit) -> tuple[float, GroceryUnit]:
    """What to buy for `grams`, rounded up: whole eggs and packs; milk by the half litre;
    by weight in 10 g steps under 100 g, 50 g steps under 1 kg, then 0.1 kg steps."""
    if grams <= 0:
        raise ValueError("grams must be positive")
    if unit.kind in (U.PIECE, U.PACK):
        return float(max(1, _steps(grams, unit.grams_per_unit))), unit.kind
    if unit.kind is U.LITRE:
        litres = _round_up(grams / unit.grams_per_unit, 0.5)
        return (round(litres * 1000), U.MILLILITRE) if litres < 1 else (litres, U.LITRE)
    if grams < 100:
        return _round_up(grams, 10), U.GRAM
    if grams < 1000:
        return _round_up(grams, 50), U.GRAM
    return round(_round_up(grams / 1000, 0.1), 1), U.KILOGRAM


def grams_for(quantity: float, unit: GroceryUnit, buying: BuyingUnit) -> float | None:
    """Grams in a quantity, to price it; None when the unit does not suit the food."""
    if unit not in buying.units:
        return None
    match unit:
        case U.GRAM:
            return quantity
        case U.KILOGRAM:
            return quantity * 1000
        case U.LITRE:
            return quantity * buying.grams_per_unit
        case U.MILLILITRE:
            return quantity * buying.grams_per_unit / 1000
        case _:
            return quantity * buying.grams_per_unit


@dataclass(frozen=True, slots=True)
class ListTotals:
    estimated_total_inr: float
    purchased_inr: float
    to_buy_inr: float
    remaining_budget_inr: float  # negative when over the budget
    unpriced_items: int


def list_totals(items: Iterable[tuple[float | None, bool]], weekly_budget_inr: float) -> ListTotals:
    """Totals of (cost or None, purchased) pairs against the week's budget."""
    total = purchased = 0.0
    unpriced = 0
    for cost, is_purchased in items:
        if cost is None:
            unpriced += 1
            continue
        total += cost
        if is_purchased:
            purchased += cost
    return ListTotals(
        estimated_total_inr=round(total, 2),
        purchased_inr=round(purchased, 2),
        to_buy_inr=round(total - purchased, 2),
        remaining_budget_inr=round(weekly_budget_inr - total, 2),
        unpriced_items=unpriced,
    )
