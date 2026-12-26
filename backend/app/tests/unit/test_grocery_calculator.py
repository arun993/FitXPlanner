"""Grocery maths (app/calculators/grocery.py): dishes to raw foods, buying units, totals."""

import pytest

from app.calculators.grocery import (
    BY_WEIGHT,
    BuyingUnit,
    RecipeInfo,
    buy_quantity,
    buying_unit,
    expand,
    grams_for,
    list_totals,
    weekly_needs,
)
from app.core.enums import GroceryUnit as U

RICE, COOKED_RICE, DAL, KHICHDI, GHEE = 1, 2, 3, 4, 5
RECIPES = {
    # 100 g of raw rice cooks to 300 g.
    COOKED_RICE: RecipeInfo(300, ((RICE, 100),)),
    # A dish of dishes: 600 g of cooked rice, 60 g of dal and 20 g of ghee make 500 g.
    KHICHDI: RecipeInfo(500, ((COOKED_RICE, 600), (DAL, 60), (GHEE, 20))),
}


def test_a_dish_becomes_its_raw_ingredients_scaled_by_its_cooked_weight() -> None:
    assert expand(COOKED_RICE, 200, RECIPES) == pytest.approx({RICE: 66.667}, abs=0.001)
    assert expand(RICE, 80, RECIPES) == {RICE: 80}
    # 250 g of khichdi is half the pot: 300 g of cooked rice (100 g raw), 30 g dal, 10 g ghee.
    assert expand(KHICHDI, 250, RECIPES) == pytest.approx({RICE: 100, DAL: 30, GHEE: 10})


def test_a_recipe_that_contains_itself_stops() -> None:
    loop = {9: RecipeInfo(100, ((9, 100),))}
    assert expand(9, 50, loop) == {9: 50}  # after the depth limit, the food itself


def test_weekly_needs_add_up_seven_days_of_every_meal() -> None:
    needs = weekly_needs([(COOKED_RICE, 300), (RICE, 50), (DAL, 40)], RECIPES)
    assert needs == pytest.approx({RICE: (100 + 50) * 7, DAL: 280})
    assert weekly_needs([(DAL, 40)], RECIPES, days=3) == {DAL: 120}


@pytest.mark.parametrize(
    ("label", "quantity_g", "serving_unit", "serving_g", "expected"),
    [
        ("1 litre", 1030, "cup", 244, BuyingUnit(U.LITRE, 1030)),
        ("1 egg", 50, "egg", 50, BuyingUnit(U.PIECE, 50)),
        (None, None, "egg", 50, BuyingUnit(U.PIECE, 50)),
        ("1 loaf (400 g)", 400, "slice", 25, BuyingUnit(U.PACK, 400)),
        ("1 kg", 1000, "g", 100, BY_WEIGHT),
        (None, None, "cup", 158, BY_WEIGHT),
    ],
)
def test_buying_units_follow_the_price_label(
    label: str | None,
    quantity_g: float | None,
    serving_unit: str,
    serving_g: float,
    expected: BuyingUnit,
) -> None:
    assert buying_unit(label, quantity_g, serving_unit, serving_g) == expected


@pytest.mark.parametrize(
    ("grams", "unit", "expected"),
    [
        (6.4, BY_WEIGHT, (10, U.GRAM)),
        (35, BY_WEIGHT, (40, U.GRAM)),
        (210, BY_WEIGHT, (250, U.GRAM)),
        (200.0000001, BY_WEIGHT, (200, U.GRAM)),
        (1050, BY_WEIGHT, (1.1, U.KILOGRAM)),
        (2450, BY_WEIGHT, (2.5, U.KILOGRAM)),
        (700, BuyingUnit(U.PIECE, 50), (14, U.PIECE)),
        (710, BuyingUnit(U.PIECE, 50), (15, U.PIECE)),
        (30, BuyingUnit(U.PIECE, 50), (1, U.PIECE)),
        (900, BuyingUnit(U.PACK, 400), (3, U.PACK)),
        (350, BuyingUnit(U.LITRE, 1030), (500, U.MILLILITRE)),
        (1708, BuyingUnit(U.LITRE, 1030), (2.0, U.LITRE)),
        (2100, BuyingUnit(U.LITRE, 1030), (2.5, U.LITRE)),
    ],
)
def test_quantities_round_up_to_what_can_be_bought(
    grams: float, unit: BuyingUnit, expected: tuple[float, U]
) -> None:
    assert buy_quantity(grams, unit) == pytest.approx(expected)


def test_buying_nothing_is_an_error() -> None:
    with pytest.raises(ValueError):
        buy_quantity(0, BY_WEIGHT)


def test_grams_for_pricing() -> None:
    milk = BuyingUnit(U.LITRE, 1030)
    assert grams_for(1.5, U.KILOGRAM, BY_WEIGHT) == 1500
    assert grams_for(250, U.GRAM, BY_WEIGHT) == 250
    assert grams_for(2, U.LITRE, milk) == 2060
    assert grams_for(500, U.MILLILITRE, milk) == 515
    assert grams_for(12, U.PIECE, BuyingUnit(U.PIECE, 50)) == 600
    # A unit that does not suit the food cannot be priced.
    assert grams_for(2, U.PIECE, BY_WEIGHT) is None
    assert grams_for(1, U.KILOGRAM, milk) is None
    assert BY_WEIGHT.units == (U.GRAM, U.KILOGRAM) and milk.units == (U.MILLILITRE, U.LITRE)


def test_totals_against_the_weekly_budget() -> None:
    totals = list_totals([(120.0, True), (80.5, False), (None, False), (300.0, False)], 450)
    assert totals.estimated_total_inr == 500.5
    assert (totals.purchased_inr, totals.to_buy_inr) == (120, 380.5)
    assert totals.remaining_budget_inr == -50.5
    assert totals.unpriced_items == 1
    assert list_totals([], 700).remaining_budget_inr == 700
