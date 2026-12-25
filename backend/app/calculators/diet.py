"""Diet plan maths: splitting the day into meals, choosing meal templates and sizing portions.

Pure functions over plain dataclasses (standard library and app.core.enums only), so every
rule is unit-tested without a database. Nutrients always come from stored food composition
(per gram here); nothing is estimated.

Portion sizing is a small convex problem. Each food's grams are bounded by realistic limits
for its place in the meal, and the objective is a weighted sum of squared *relative*
deviations from the targets:

    each meal's calories            weight 1     (both directions)
    the day's calories              weight 10    (both directions)
    the day's protein               weight 6 below the target, 1 above it
    the day's carbohydrate          weight 0.5   (both directions)
    the day's fat                   weight 1     (both directions)
    the day's fibre                 weight 0.3   (below the target only)
    the day's cost                  weight 8     (above the budget only)
    each portion's size             weight 0.05  (distance from the template's usual portion)

It is minimised by projected gradient descent, then the grams are rounded to each food's
step (whole rotis and eggs, 25 g of rice) and improved one step at a time.
"""

from __future__ import annotations

import math
import random
from collections.abc import Sequence
from dataclasses import dataclass

from app.core.enums import MealType

# Share of the day's calories per meal, by meals per day (brief §6: up to five meals).
SLOT_SHARES: dict[int, tuple[tuple[MealType, float], ...]] = {
    3: ((MealType.BREAKFAST, 0.30), (MealType.LUNCH, 0.40), (MealType.DINNER, 0.30)),
    4: (
        (MealType.BREAKFAST, 0.25),
        (MealType.LUNCH, 0.35),
        (MealType.EVENING_SNACK, 0.15),
        (MealType.DINNER, 0.25),
    ),
    5: (
        (MealType.BREAKFAST, 0.25),
        (MealType.MID_MORNING_SNACK, 0.10),
        (MealType.LUNCH, 0.30),
        (MealType.EVENING_SNACK, 0.10),
        (MealType.DINNER, 0.25),
    ),
}

W_MEAL_KCAL = 1.0
W_DAY_KCAL = 10.0
W_PROTEIN_SHORT = 6.0
W_PROTEIN_OVER = 1.0
W_CARBS = 0.5
W_FAT = 1.0
W_FIBRE_SHORT = 0.3
W_OVER_BUDGET = 8.0
W_PORTION = 0.05

MAX_ITERATIONS = 3000
MAX_STEP_PASSES = 200


def meal_slots(meals_per_day: int) -> tuple[tuple[MealType, float], ...]:
    """(meal, share of the day's calories) for 3, 4 or 5 meals a day."""
    try:
        return SLOT_SHARES[meals_per_day]
    except KeyError as exc:
        raise ValueError("meals_per_day must be 3, 4 or 5") from exc


@dataclass(frozen=True, slots=True)
class DayTargets:
    kcal: float
    protein_g: float
    carbs_g: float
    fat_g: float
    fibre_g: float
    budget_inr: float
    meal_kcal: tuple[float, ...]  # one per meal, in meal order

    def __post_init__(self) -> None:
        if min(self.kcal, self.protein_g, self.carbs_g, self.fat_g, self.budget_inr) <= 0:
            raise ValueError("targets and budget must be positive")
        if self.fibre_g < 0:
            raise ValueError("the fibre target cannot be negative (0 means none)")
        if not self.meal_kcal or min(self.meal_kcal) <= 0:
            raise ValueError("every meal needs a positive calorie target")


@dataclass(frozen=True, slots=True)
class PortionItem:
    """One food in one meal. Nutrients and cost are per gram of the food as weighed."""

    meal: int  # index into DayTargets.meal_kcal
    kcal: float
    protein_g: float
    carbs_g: float
    fat_g: float
    fibre_g: float
    cost_inr: float
    usual_g: float
    min_g: float
    max_g: float
    step_g: float

    def __post_init__(self) -> None:
        # min_g = 0 marks an optional side, used only when it helps (and then dropped at 0 g).
        if not (0 <= self.min_g <= self.usual_g <= self.max_g and self.max_g > self.min_g):
            raise ValueError("portion limits must satisfy 0 <= min <= usual <= max, min < max")
        if self.step_g <= 0:
            raise ValueError("step_g must be positive")


@dataclass(frozen=True, slots=True)
class DayTotals:
    kcal: float
    protein_g: float
    carbs_g: float
    fat_g: float
    fibre_g: float
    cost_inr: float
    meal_kcal: tuple[float, ...]


def day_totals(items: Sequence[PortionItem], grams: Sequence[float], meals: int) -> DayTotals:
    meal_kcal = [0.0] * meals
    for item, g in zip(items, grams, strict=True):
        meal_kcal[item.meal] += item.kcal * g

    def total(field: str) -> float:
        return sum(getattr(item, field) * g for item, g in zip(items, grams, strict=True))

    return DayTotals(
        kcal=total("kcal"),
        protein_g=total("protein_g"),
        carbs_g=total("carbs_g"),
        fat_g=total("fat_g"),
        fibre_g=total("fibre_g"),
        cost_inr=total("cost_inr"),
        meal_kcal=tuple(meal_kcal),
    )


# --- Objective -----------------------------------------------------------------------------
# Every term is weight × (relative deviation)², where the deviation is linear in the grams,
# so the objective is convex and its gradient is exact.


def _terms() -> list[tuple[float, float, str]]:
    """(weight below target, weight above target, field) for the whole-day terms."""
    return [
        (W_DAY_KCAL, W_DAY_KCAL, "kcal"),
        (W_PROTEIN_SHORT, W_PROTEIN_OVER, "protein_g"),
        (W_CARBS, W_CARBS, "carbs_g"),
        (W_FAT, W_FAT, "fat_g"),
        (W_FIBRE_SHORT, 0.0, "fibre_g"),
        (0.0, W_OVER_BUDGET, "cost_inr"),
    ]


def _target_of(targets: DayTargets, field: str) -> float:
    return targets.budget_inr if field == "cost_inr" else getattr(targets, field)


def objective(items: Sequence[PortionItem], grams: Sequence[float], targets: DayTargets) -> float:
    totals = day_totals(items, grams, len(targets.meal_kcal))
    value = 0.0
    for below, above, field in _terms():
        target = _target_of(targets, field)
        if target <= 0:
            continue  # no target (fibre may be 0): nothing to meet
        deviation = (getattr(totals, field) - target) / target
        value += (below if deviation < 0 else above) * deviation**2
    for actual, target in zip(totals.meal_kcal, targets.meal_kcal, strict=True):
        value += W_MEAL_KCAL * ((actual - target) / target) ** 2
    for item, g in zip(items, grams, strict=True):
        value += W_PORTION * ((g - item.usual_g) / (item.max_g - item.min_g)) ** 2
    return value


def _gradient(
    items: Sequence[PortionItem], grams: Sequence[float], targets: DayTargets
) -> list[float]:
    totals = day_totals(items, grams, len(targets.meal_kcal))
    gradient = [0.0] * len(items)
    for below, above, field in _terms():
        target = _target_of(targets, field)
        if target <= 0:
            continue
        deviation = (getattr(totals, field) - target) / target
        weight = below if deviation < 0 else above
        if weight:
            for i, item in enumerate(items):
                gradient[i] += 2 * weight * deviation * getattr(item, field) / target
    for meal, (actual, target) in enumerate(zip(totals.meal_kcal, targets.meal_kcal, strict=True)):
        deviation = (actual - target) / target
        for i, item in enumerate(items):
            if item.meal == meal:
                gradient[i] += 2 * W_MEAL_KCAL * deviation * item.kcal / target
    for i, (item, g) in enumerate(zip(items, grams, strict=True)):
        gradient[i] += 2 * W_PORTION * (g - item.usual_g) / (item.max_g - item.min_g) ** 2
    return gradient


def _lipschitz(items: Sequence[PortionItem], targets: DayTargets) -> float:
    """An upper bound on the gradient's Lipschitz constant, for a safe fixed step size."""
    bound = 0.0
    for below, above, field in _terms():
        target = _target_of(targets, field)
        if target <= 0:
            continue
        bound += 2 * max(below, above) * sum((getattr(i, field) / target) ** 2 for i in items)
    for meal, target in enumerate(targets.meal_kcal):
        bound += 2 * W_MEAL_KCAL * sum((i.kcal / target) ** 2 for i in items if i.meal == meal)
    bound += max(2 * W_PORTION / (i.max_g - i.min_g) ** 2 for i in items)
    return bound


def _clip(value: float, item: PortionItem) -> float:
    return min(max(value, item.min_g), item.max_g)


def _snap(value: float, item: PortionItem) -> float:
    """Nearest allowed portion: min_g plus whole steps, never above max_g."""
    steps = round((value - item.min_g) / item.step_g)
    largest = math.floor((item.max_g - item.min_g) / item.step_g + 1e-9)
    return round(item.min_g + min(max(steps, 0), largest) * item.step_g, 1)


def optimise_portions(items: Sequence[PortionItem], targets: DayTargets) -> list[float]:
    """Grams for each item: practical portions that best meet the targets (see module doc)."""
    if not items:
        raise ValueError("a plan needs at least one food")
    if {item.meal for item in items} - set(range(len(targets.meal_kcal))):
        raise ValueError("every item must belong to one of the target meals")

    # 1. Continuous solution: projected gradient descent with a fixed safe step.
    grams = [item.usual_g for item in items]
    step = 1 / _lipschitz(items, targets)
    for _ in range(MAX_ITERATIONS):
        gradient = _gradient(items, grams, targets)
        moved = [
            _clip(g - step * d, item) for g, d, item in zip(grams, gradient, items, strict=True)
        ]
        change = max(abs(a - b) for a, b in zip(moved, grams, strict=True))
        grams = moved
        if change < 1e-3:
            break

    # 2. Practical portions: snap to steps, then move one step at a time while that helps.
    grams = [_snap(g, item) for g, item in zip(grams, items, strict=True)]
    best = objective(items, grams, targets)
    for _ in range(MAX_STEP_PASSES):
        best_move: tuple[float, int, float] | None = None
        for i, item in enumerate(items):
            for direction in (-1, 1):
                candidate = _snap(grams[i] + direction * item.step_g, item)
                if candidate == grams[i]:
                    continue
                trial = list(grams)
                trial[i] = candidate
                value = objective(items, trial, targets)
                if value < best - 1e-12 and (best_move is None or value < best_move[0]):
                    best_move = (value, i, candidate)
        if best_move is None:
            break
        best, index, candidate = best_move
        grams[index] = candidate
    return grams


# --- Choosing meal templates ------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class TemplateOption:
    """A meal template the user can eat, measured at its usual, smallest and largest
    portions (optional sides excluded)."""

    key: str
    kcal: float
    protein_g: float
    cost_inr: float
    min_kcal: float
    max_kcal: float
    liked: bool = False
    main_foods: frozenset[str] = frozenset()  # e.g. the dal or paneer, to avoid repeats

    def __post_init__(self) -> None:
        if not 0 < self.min_kcal <= self.kcal <= self.max_kcal:
            raise ValueError("template energy must satisfy 0 < min <= usual <= max")


TEMPERATURE = 0.25
W_CHOICE_PROTEIN = 2.0
W_CHOICE_COST = 1.5
W_CHOICE_CAPACITY = 6.0
W_CHOICE_LIKED = 0.5
W_CHOICE_REPEAT = 0.75


def template_score(
    option: TemplateOption, meal_kcal: float, targets: DayTargets, used_foods: frozenset[str]
) -> float:
    """Higher is better. The template is scaled towards the meal's calories within its own
    portion limits; then it scores for protein (up to 120 % of the meal's share), loses for
    cost above the meal's share of the budget and for calories it cannot reach or must
    exceed, and gains for foods the user likes. A main food already in today's plan costs."""
    scale = min(max(meal_kcal, option.min_kcal), option.max_kcal) / option.kcal
    share = meal_kcal / targets.kcal
    protein_fit = (option.protein_g * scale) / (targets.protein_g * share)
    over_budget = max(0.0, (option.cost_inr * scale) / (targets.budget_inr * share) - 1)
    out_of_reach = max(0.0, 1 - option.max_kcal / meal_kcal, option.min_kcal / meal_kcal - 1)
    score = (
        W_CHOICE_PROTEIN * min(protein_fit, 1.2)
        - W_CHOICE_COST * over_budget
        - W_CHOICE_CAPACITY * out_of_reach
    )
    if option.liked:
        score += W_CHOICE_LIKED
    if option.main_foods & used_foods:
        score -= W_CHOICE_REPEAT
    return score


def choose_templates(
    options_by_meal: Sequence[Sequence[TemplateOption]], targets: DayTargets, seed: int
) -> list[TemplateOption]:
    """One template per meal, drawn with probability rising with its score. The same seed
    gives the same plan; a new seed gives a different, equally sensible one."""
    if len(options_by_meal) != len(targets.meal_kcal):
        raise ValueError("one list of options is needed per meal")
    rng = random.Random(seed)
    chosen: list[TemplateOption] = []
    used_keys: set[str] = set()
    used_foods: frozenset[str] = frozenset()
    for meal, options in enumerate(options_by_meal):
        fresh = [option for option in options if option.key not in used_keys] or list(options)
        if not fresh:
            raise ValueError(f"no template for meal {meal}")
        scores = [
            template_score(option, targets.meal_kcal[meal], targets, used_foods) for option in fresh
        ]
        top = max(scores)
        weights = [math.exp((score - top) / TEMPERATURE) for score in scores]
        pick = rng.choices(fresh, weights=weights, k=1)[0]
        chosen.append(pick)
        used_keys.add(pick.key)
        used_foods |= pick.main_foods
    return chosen
