import pytest

from app.calculators.nutrition import (
    Ingredient,
    Nutrients,
    cost_for,
    energy_from_macros,
    nutrients_for,
    raw_ingredient_quantity,
    recipe_composition,
    total_nutrients,
)

# Illustrative per-100 g values for the maths only (real data comes from the food database).
RICE_RAW = Nutrients(kcal=350, protein_g=7, carbs_g=78, fat_g=0.5, fibre_g=1)
DAL_RAW = Nutrients(kcal=340, protein_g=24, carbs_g=55, fat_g=1.5, fibre_g=8)
OIL = Nutrients(kcal=900, fat_g=100)


def test_nutrients_scale_linearly_with_grams() -> None:
    result = nutrients_for(DAL_RAW, 40)

    assert result.kcal == pytest.approx(136)
    assert result.protein_g == pytest.approx(9.6)
    assert result.fibre_g == pytest.approx(3.2)


def test_zero_grams_gives_zero_and_negative_is_rejected() -> None:
    assert nutrients_for(DAL_RAW, 0) == Nutrients()
    with pytest.raises(ValueError):
        nutrients_for(DAL_RAW, -1)


def test_total_nutrients_adds_every_field() -> None:
    total = total_nutrients([nutrients_for(RICE_RAW, 100), nutrients_for(OIL, 5)])

    assert total.kcal == pytest.approx(395)
    assert total.fat_g == pytest.approx(5.5)
    assert total.protein_g == pytest.approx(7)


def test_rounding_matches_database_precision() -> None:
    value = Nutrients(kcal=123.456, protein_g=1.23456, carbs_g=0, fat_g=0, fibre_g=0)
    assert value.rounded() == Nutrients(kcal=123.5, protein_g=1.23)


@pytest.mark.parametrize(
    ("grams", "price", "per_g", "expected"),
    [(250, 70, 1000, 17.5), (150, 84, 600, 21.0), (30, None, 1000, None), (30, 50, None, None)],
)
def test_cost_is_proportional_to_quantity(
    grams: float, price: float | None, per_g: float | None, expected: float | None
) -> None:
    result = cost_for(grams, price, per_g)
    assert result == (pytest.approx(expected) if expected is not None else None)


def test_cooked_rice_spreads_raw_nutrients_over_cooked_weight() -> None:
    # 100 g raw rice cooks to 300 g: nutrients per 100 g are one third of the raw values.
    dish = recipe_composition([Ingredient(RICE_RAW, 100, cost_inr=6)], total_yield_g=300)

    assert dish.per_100g.kcal == pytest.approx(116.67, abs=0.01)
    assert dish.per_100g.carbs_g == pytest.approx(26, abs=0.01)
    assert dish.total.kcal == pytest.approx(350)
    assert dish.cost_per_100g_inr == pytest.approx(2)


def test_recipe_cost_is_unknown_if_any_ingredient_has_no_price() -> None:
    dish = recipe_composition(
        [Ingredient(DAL_RAW, 50, cost_inr=6), Ingredient(OIL, 5, cost_inr=None)],
        total_yield_g=250,
    )

    assert dish.total.kcal == pytest.approx(215)  # 170 + 45
    assert dish.total_cost_inr is None
    assert dish.cost_per_100g_inr is None


def test_recipe_rejects_empty_or_zero_yield() -> None:
    with pytest.raises(ValueError):
        recipe_composition([], total_yield_g=100)
    with pytest.raises(ValueError):
        recipe_composition([Ingredient(RICE_RAW, 100)], total_yield_g=0)


def test_raw_quantity_for_grocery_list() -> None:
    # 600 g cooked rice from a recipe of 100 g raw rice → 300 g cooked needs 200 g raw rice.
    assert raw_ingredient_quantity(600, 100, 300) == pytest.approx(200)


def test_atwater_energy_check() -> None:
    assert energy_from_macros(protein_g=10, carbs_g=20, fat_g=5, fibre_g=2) == 169
