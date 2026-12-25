"""Budget maths: value for money and like-for-like food swaps.

Pure functions (standard library and app.core.enums only). Nutrients and costs are per gram
of the food as weighed, from stored composition data and the user's prices.

A swap replaces one food in a meal with another of the same role (dal for paneer, roti for
rice). The substitute's grams are chosen so the meal keeps what the food was there for:
protein for protein foods and dairy, energy for staples and fats, and the same weight for
vegetables and fruit.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from enum import StrEnum

from app.core.enums import MealRole


class Metric(StrEnum):
    PROTEIN = "protein"
    KCAL = "kcal"


class MatchBy(StrEnum):
    PROTEIN = "protein"
    KCAL = "kcal"
    WEIGHT = "weight"


MATCH_BY_ROLE: dict[MealRole, MatchBy] = {
    MealRole.PROTEIN: MatchBy.PROTEIN,
    MealRole.DAIRY: MatchBy.PROTEIN,
    MealRole.STAPLE: MatchBy.KCAL,
    MealRole.FAT: MatchBy.KCAL,
    MealRole.VEGETABLE: MatchBy.WEIGHT,
    MealRole.FRUIT: MatchBy.WEIGHT,
    MealRole.MIXED_DISH: MatchBy.KCAL,
    MealRole.BEVERAGE: MatchBy.KCAL,
    MealRole.OTHER: MatchBy.KCAL,
}

# A substitute needing more than this many times the original weight (or more than
# MAX_SWAP_G) is not a realistic swap: 100 g of paneer is not "replaced" by 550 g of curd.
MAX_WEIGHT_FACTOR = 3.0
MAX_SWAP_G = 600.0
# A protein-matched swap may change the meal's energy by at most this share of the
# original food's energy (or 60 kcal), so dal does not become a plate of peanuts.
MAX_KCAL_CHANGE = 0.5
MIN_KCAL_CHANGE = 60.0


@dataclass(frozen=True, slots=True)
class FoodValue:
    """One food's nutrients and cost per gram. cost_inr is None when it has no price."""

    key: int
    kcal: float
    protein_g: float
    cost_inr: float | None
    step_g: float = 5.0  # practical portion step (a whole egg, a roti's flour)


def per_rupee(food: FoodValue, metric: Metric) -> float | None:
    """Grams of protein, or kcal, per ₹1. None without a positive price."""
    if food.cost_inr is None or food.cost_inr <= 0:
        return None
    amount = food.protein_g if metric is Metric.PROTEIN else food.kcal
    return amount / food.cost_inr


def rank_by_value(foods: Iterable[FoodValue], metric: Metric) -> list[tuple[FoodValue, float]]:
    """Foods with a price, best value first (ties by key, for a stable order)."""
    scored = [(food, value) for food in foods if (value := per_rupee(food, metric)) is not None]
    return sorted(scored, key=lambda pair: (-pair[1], pair[0].key))


def round_to_step(grams: float, step: float) -> float:
    """Nearest whole step, at least one step (one egg, one roti's flour)."""
    return round(max(1, round(grams / step)) * step, 1)


def matched_grams(old: FoodValue, old_g: float, new: FoodValue, by: MatchBy) -> float | None:
    """Grams of `new` giving the same protein, energy or weight as `old_g` of `old`.

    None when `new` has none of what is matched (no protein in oil).
    """
    if by is MatchBy.WEIGHT:
        return round_to_step(old_g, new.step_g)
    attribute = "protein_g" if by is MatchBy.PROTEIN else "kcal"
    per_gram = getattr(new, attribute)
    if per_gram <= 0:
        return None
    return round_to_step(getattr(old, attribute) * old_g / per_gram, new.step_g)


@dataclass(frozen=True, slots=True)
class Swap:
    food: FoodValue
    grams: float
    kcal_change: float
    protein_change: float
    cost_change: float | None  # negative saves money; None when either has no price


def swap(old: FoodValue, old_g: float, new: FoodValue, by: MatchBy) -> Swap | None:
    """The substitute's portion and the differences it makes, or None when unrealistic."""
    grams = matched_grams(old, old_g, new, by)
    if grams is None or grams > min(MAX_SWAP_G, max(MAX_WEIGHT_FACTOR * old_g, 100)):
        return None
    kcal_change = new.kcal * grams - old.kcal * old_g
    if by is MatchBy.PROTEIN and abs(kcal_change) > max(
        MAX_KCAL_CHANGE * old.kcal * old_g, MIN_KCAL_CHANGE
    ):
        return None
    cost_change = None
    if old.cost_inr is not None and new.cost_inr is not None:
        cost_change = new.cost_inr * grams - old.cost_inr * old_g
    return Swap(
        food=new,
        grams=grams,
        kcal_change=kcal_change,
        protein_change=new.protein_g * grams - old.protein_g * old_g,
        cost_change=cost_change,
    )


def swap_options(
    old: FoodValue, old_g: float, candidates: Sequence[FoodValue], by: MatchBy
) -> list[Swap]:
    """Realistic substitutes, cheapest first; unpriced ones last."""
    swaps = [s for c in candidates if c.key != old.key and (s := swap(old, old_g, c, by))]
    return sorted(
        swaps,
        key=lambda s: (
            s.cost_change is None,
            s.cost_change if s.cost_change is not None else 0.0,
            -s.protein_change,
            s.food.key,
        ),
    )


def best_saving(
    old: FoodValue, old_g: float, candidates: Sequence[FoodValue], by: MatchBy
) -> Swap | None:
    """The cheapest substitute that saves money and does not lose more than 10 % of the
    original food's protein; None when no swap saves anything."""
    for option in swap_options(old, old_g, candidates, by):
        if option.cost_change is None or option.cost_change >= -0.01:
            return None  # sorted: nothing further saves money
        if option.protein_change >= -0.1 * old.protein_g * old_g:
            return option
    return None


def swap_limits(grams: float, step: float) -> tuple[float, float, float]:
    """(min, usual, max) portion limits for a swapped-in food, on its step grid, so the
    optimiser can still adjust it: about half to one and a half times the matched portion."""
    usual = round_to_step(grams, step)
    low = round_to_step(usual * 0.5, step)
    high = max(round_to_step(usual * 1.5, step), round(low + step, 1))
    return low, usual, high
