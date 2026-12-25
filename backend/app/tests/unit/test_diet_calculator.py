"""Diet plan maths: meal split, portion optimiser and template choice (no packages needed)."""

import pytest

from app.calculators.diet import (
    DayTargets,
    PortionItem,
    TemplateOption,
    choose_templates,
    day_totals,
    meal_slots,
    objective,
    optimise_portions,
    template_score,
)
from app.core.enums import MealType

# Illustrative per-gram values for the maths only (real plans read the food catalog).
RICE = {"kcal": 1.25, "protein_g": 0.028, "carbs_g": 0.274, "fat_g": 0.002, "fibre_g": 0.01}
DAL = {"kcal": 1.15, "protein_g": 0.075, "carbs_g": 0.19, "fat_g": 0.005, "fibre_g": 0.03}
OIL = {"kcal": 8.84, "protein_g": 0.0, "carbs_g": 0.0, "fat_g": 1.0, "fibre_g": 0.0}


def portion(food: dict, meal: int = 0, cost: float = 0.05, **limits: float) -> PortionItem:
    usual, low, high, step = (limits.get(k) for k in ("usual", "low", "high", "step"))
    return PortionItem(
        meal=meal,
        cost_inr=cost,
        usual_g=usual if usual is not None else 150,
        min_g=low if low is not None else 50,
        max_g=high if high is not None else 400,
        step_g=step if step is not None else 25,
        **food,
    )


def targets(kcal: float = 800, protein: float = 30, budget: float = 100, **extra) -> DayTargets:
    meals = extra.pop("meals", (kcal,))
    return DayTargets(
        kcal=kcal,
        protein_g=protein,
        carbs_g=extra.get("carbs", 130),
        fat_g=extra.get("fat", 15),
        fibre_g=extra.get("fibre", 10),
        budget_inr=budget,
        meal_kcal=meals,
    )


def on_grid(item: PortionItem, grams: float) -> bool:
    steps = (grams - item.min_g) / item.step_g
    return item.min_g <= grams <= item.max_g and abs(steps - round(steps)) < 1e-9


# --- Meal split ----------------------------------------------------------------------------


@pytest.mark.parametrize("meals", [3, 4, 5])
def test_meal_shares_cover_the_day(meals: int) -> None:
    slots = meal_slots(meals)
    assert len(slots) == meals
    assert sum(share for _, share in slots) == pytest.approx(1)
    assert slots[0][0] is MealType.BREAKFAST and slots[-1][0] is MealType.DINNER


def test_meal_count_outside_three_to_five_is_rejected() -> None:
    with pytest.raises(ValueError):
        meal_slots(6)


@pytest.mark.parametrize(
    "limits", [{"low": 60, "usual": 50}, {"usual": 500}, {"low": 400}, {"step": 0}]
)
def test_portion_limits_must_be_consistent(limits: dict) -> None:
    with pytest.raises(ValueError):
        portion(RICE, **limits)


def test_targets_must_be_positive() -> None:
    with pytest.raises(ValueError):
        targets(budget=0)
    with pytest.raises(ValueError):
        targets(meals=())


# --- Portions ------------------------------------------------------------------------------


def test_portions_meet_calories_and_protein_on_practical_steps() -> None:
    items = [portion(RICE), portion(DAL), portion(OIL, usual=5, low=5, high=10, step=5)]
    goal = targets(kcal=800, protein=30)

    grams = optimise_portions(items, goal)

    totals = day_totals(items, grams, 1)
    assert totals.kcal == pytest.approx(800, rel=0.05)
    assert totals.protein_g >= 30 * 0.95
    assert all(on_grid(item, g) for item, g in zip(items, grams, strict=True))


def test_portions_stay_within_limits_when_targets_are_out_of_reach() -> None:
    items = [portion(RICE, high=200), portion(DAL, high=200)]

    grams = optimise_portions(items, targets(kcal=5000, protein=200))

    assert grams == [200, 200]


def test_the_budget_moves_portions_to_the_cheaper_food() -> None:
    cheap, dear = portion(DAL, cost=0.05), portion(DAL, cost=0.6)
    roomy = optimise_portions([cheap, dear], targets(kcal=460, budget=500))
    tight = optimise_portions([cheap, dear], targets(kcal=460, budget=60))

    assert tight[1] < roomy[1]
    assert tight[0] > roomy[0]


def test_a_side_is_left_out_when_the_meal_does_not_need_it() -> None:
    items = [
        portion(RICE, usual=200, low=100, high=300),
        portion(OIL, usual=5, low=0, high=10, step=5),
    ]

    grams = optimise_portions(items, targets(kcal=250, protein=7, carbs=55, fat=0.5))

    assert grams[1] == 0


def test_each_meal_is_sized_towards_its_own_share() -> None:
    items = [portion(RICE, meal=0), portion(RICE, meal=1)]

    grams = optimise_portions(items, targets(kcal=750, meals=(250, 500)))

    assert grams[1] > grams[0]


def test_falling_short_of_protein_costs_more_than_exceeding_it() -> None:
    # A food that only adds protein: 300 g is 7.5 g short of 30 g, 500 g is 7.5 g over,
    # and both are 100 g from the usual portion.
    protein_only = {"kcal": 0, "protein_g": 0.075, "carbs_g": 0, "fat_g": 0, "fibre_g": 0}
    item = [portion(protein_only, usual=400, low=10, high=1000, step=10, cost=0)]
    goal = targets(protein=30)

    assert objective(item, [300], goal) > objective(item, [500], goal)


def test_the_optimiser_is_deterministic() -> None:
    items = [portion(RICE), portion(DAL), portion(OIL, usual=5, low=5, high=10, step=5)]
    goal = targets()
    assert optimise_portions(items, goal) == optimise_portions(items, goal)


def test_items_must_belong_to_a_meal() -> None:
    with pytest.raises(ValueError):
        optimise_portions([portion(RICE, meal=2)], targets())
    with pytest.raises(ValueError):
        optimise_portions([], targets())


# --- Template choice -----------------------------------------------------------------------


def option(key: str, **values: float | bool | frozenset) -> TemplateOption:
    defaults: dict = {
        "kcal": 500,
        "protein_g": 20,
        "cost_inr": 30,
        "min_kcal": 300,
        "max_kcal": 900,
    }
    defaults.update(values)
    return TemplateOption(key=key, **defaults)


def test_score_prefers_protein_affordability_reach_and_likes() -> None:
    goal = targets(kcal=2000, protein=80, budget=150, meals=(500, 1500))

    def score(candidate: TemplateOption, used: frozenset[str] = frozenset()) -> float:
        return template_score(candidate, 500, goal, used)

    base = option("base")
    assert score(option("protein", protein_g=30)) > score(base)
    assert score(option("dear", cost_inr=120)) < score(base)
    assert score(option("small", kcal=200, min_kcal=100, max_kcal=250)) < score(base)
    assert score(option("liked", liked=True)) > score(base)
    repeat = option("repeat", main_foods=frozenset({"dal"}))
    assert score(repeat, frozenset({"dal"})) < score(repeat)


def test_choice_is_reproducible_and_varies_with_the_seed() -> None:
    goal = targets(kcal=1500, meals=(500, 500, 500))
    options = [[option(name) for name in "abcd"]] * 3

    first = choose_templates(options, goal, seed=7)
    assert first == choose_templates(options, goal, seed=7)
    assert len({option.key for option in first}) == 3  # no template twice in a day
    plans = {tuple(o.key for o in choose_templates(options, goal, seed=s)) for s in range(10)}
    assert len(plans) > 1


def test_choice_needs_options_for_every_meal() -> None:
    with pytest.raises(ValueError):
        choose_templates([[option("a")]], targets(meals=(400, 400)), seed=1)


def test_a_zero_fibre_target_is_simply_not_a_goal() -> None:
    items = [portion(RICE), portion(DAL)]
    grams = optimise_portions(items, targets(kcal=600, fibre=0))
    assert day_totals(items, grams, 1).kcal == pytest.approx(600, rel=0.05)
    with pytest.raises(ValueError):
        targets(fibre=-1)
