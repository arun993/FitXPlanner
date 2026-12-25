"""Value for money and like-for-like swaps; meal names after a swap (no packages needed)."""

import pytest

from app.calculators.budget import (
    FoodValue,
    MatchBy,
    Metric,
    best_saving,
    matched_grams,
    per_rupee,
    rank_by_value,
    swap,
    swap_limits,
    swap_options,
)
from app.services.diet_names import renamed_meal, short_food_name

# Per gram, rounded from the catalog (cost from the price estimates): illustrative only.
PANEER = FoodValue(key=1, kcal=2.58, protein_g=0.189, cost_inr=0.44, step_g=25)
SOYA_CHUNKS = FoodValue(key=2, kcal=3.27, protein_g=0.515, cost_inr=0.18, step_g=10)
TOFU = FoodValue(key=3, kcal=1.44, protein_g=0.173, cost_inr=0.35, step_g=25)
PEANUTS = FoodValue(key=4, kcal=5.2, protein_g=0.237, cost_inr=0.14, step_g=5)
EGG = FoodValue(key=5, kcal=1.48, protein_g=0.134, cost_inr=0.14, step_g=50)
OIL = FoodValue(key=6, kcal=8.84, protein_g=0.0, cost_inr=0.22, step_g=5)
CURD = FoodValue(key=7, kcal=0.61, protein_g=0.035, cost_inr=0.08, step_g=25)
UNPRICED = FoodValue(key=8, kcal=2.0, protein_g=0.2, cost_inr=None, step_g=10)


def test_value_per_rupee() -> None:
    assert per_rupee(SOYA_CHUNKS, Metric.PROTEIN) == pytest.approx(2.86, abs=0.01)
    assert per_rupee(PANEER, Metric.PROTEIN) == pytest.approx(0.43, abs=0.01)
    assert per_rupee(OIL, Metric.KCAL) == pytest.approx(40.2, abs=0.1)
    assert per_rupee(UNPRICED, Metric.PROTEIN) is None
    assert per_rupee(FoodValue(9, 1, 1, 0.0), Metric.PROTEIN) is None


def test_ranking_puts_the_best_value_first_and_skips_unpriced_foods() -> None:
    ranked = rank_by_value([PANEER, UNPRICED, SOYA_CHUNKS, TOFU], Metric.PROTEIN)
    assert [food.key for food, _ in ranked] == [SOYA_CHUNKS.key, TOFU.key, PANEER.key]


def test_matched_grams_keep_protein_energy_or_weight_on_practical_steps() -> None:
    # 100 g paneer has 18.9 g protein: 36.7 g soya chunks, rounded to 40 g.
    assert matched_grams(PANEER, 100, SOYA_CHUNKS, MatchBy.PROTEIN) == 40
    # Eggs come whole: 141 g rounds to three eggs.
    assert matched_grams(PANEER, 100, EGG, MatchBy.PROTEIN) == 150
    assert matched_grams(PANEER, 100, TOFU, MatchBy.KCAL) == 175  # 258 kcal / 1.44
    assert matched_grams(PANEER, 80, TOFU, MatchBy.WEIGHT) == 75
    assert matched_grams(PANEER, 100, OIL, MatchBy.PROTEIN) is None  # oil has no protein


def test_a_swap_reports_its_differences() -> None:
    option = swap(PANEER, 100, SOYA_CHUNKS, MatchBy.PROTEIN)
    assert option is not None
    assert option.grams == 40
    assert option.cost_change == pytest.approx(40 * 0.18 - 100 * 0.44)
    assert option.protein_change == pytest.approx(40 * 0.515 - 18.9)
    assert option.kcal_change == pytest.approx(40 * 3.27 - 258)


def test_unrealistic_swaps_are_left_out() -> None:
    # 100 g paneer is not replaced by 550 g of curd (over 3 times the weight).
    assert swap(PANEER, 100, CURD, MatchBy.PROTEIN) is None
    # Matching two eggs' protein with peanuts nearly doubles the energy (148 -> 286 kcal).
    assert swap(EGG, 100, PEANUTS, MatchBy.PROTEIN) is None


def test_options_come_cheapest_first_with_unpriced_ones_last() -> None:
    options = swap_options(PANEER, 100, [TOFU, UNPRICED, SOYA_CHUNKS, EGG, PANEER], MatchBy.PROTEIN)
    assert [o.food.key for o in options] == [SOYA_CHUNKS.key, EGG.key, TOFU.key, UNPRICED.key]
    assert options[-1].cost_change is None


def test_best_saving_needs_a_real_saving_without_losing_protein() -> None:
    best = best_saving(PANEER, 100, [TOFU, SOYA_CHUNKS], MatchBy.PROTEIN)
    assert best is not None and best.food.key == SOYA_CHUNKS.key
    assert best_saving(SOYA_CHUNKS, 40, [PANEER, TOFU], MatchBy.PROTEIN) is None
    # A cheaper option that loses over 10 % of the protein is not taken.
    weak = FoodValue(key=11, kcal=2.0, protein_g=0.1, cost_inr=0.01, step_g=100)
    assert best_saving(PANEER, 100, [weak], MatchBy.KCAL) is None


@pytest.mark.parametrize(("grams", "step"), [(40, 10), (150, 50), (12.8, 5), (30, 30)])
def test_swap_limits_sit_on_the_step_grid(grams: float, step: float) -> None:
    low, usual, high = swap_limits(grams, step)
    assert 0 < low <= usual < high
    for value in (low, usual, high):
        assert value / step == pytest.approx(round(value / step))


# --- Meal names ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "unit", "short"),
    [
        ("Soya chunks (defatted soy flour)", "g", "soya chunks"),
        ("Chicken, poultry, breast, skinless", "g", "chicken"),
        ("Kala chana, boiled", "cup", "kala chana"),
        ("Wheat flour, atta", "roti", "roti"),
        ("Paneer", "g", "paneer"),
    ],
)
def test_short_food_names(name: str, unit: str, short: str) -> None:
    assert short_food_name(name, unit) == short


def test_meal_names_follow_a_swap() -> None:
    assert (
        renamed_meal("Roti, paneer and peas", "paneer", "soya chunks")
        == "Roti, soya chunks and peas"
    )
    assert renamed_meal("Chicken curry with rice", "chicken", "egg") == "Egg curry with rice"
    # "Kala chana" is called "chana" in the meal.
    assert renamed_meal("Rice and chana curry", "kala chana", "rajma") == "Rice and rajma curry"
    assert renamed_meal("Seasonal fruit", "banana", "guava", mention=False) == "Seasonal fruit"
    named = renamed_meal("Moong dal khichdi", "ghee", "sunflower oil")
    assert named == "Moong dal khichdi (sunflower oil instead of ghee)"
    again = renamed_meal(named, "sunflower oil", "rice bran oil")
    assert again == "Moong dal khichdi (rice bran oil instead of ghee)"
    assert renamed_meal(again, "rice bran oil", "ghee") == "Moong dal khichdi"
    assert renamed_meal("Curd rice", "rice", "rice") == "Curd rice"
