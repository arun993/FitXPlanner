"""The food catalog built from the committed IFCT 2017 and USDA SR28 extracts.

Runs without installed packages: app/data/foods/build.py uses only the standard library,
app.core.enums and the nutrition calculator.
"""

from dataclasses import replace

import pytest

from app.core.enums import Allergen, DietPreference, FoodKind, PreparationState
from app.data.foods import build
from app.data.foods.build import (
    IFCT_SOURCE,
    KJ_PER_KCAL,
    USDA_SOURCE,
    CatalogError,
    build_catalog,
    cooked_yield_g,
    ifct_energy_mismatch,
    ifct_rows,
    local_names,
    prices,
)
from app.data.foods.catalog import CATEGORIES, CURATED, IFCT_EXCLUDED, RECIPES, RecipeSpec


@pytest.fixture(scope="module")
def by_slug() -> dict[str, build.FoodRecord]:
    return {record.slug: record for record in build_catalog()}


def _row(**values: str) -> dict[str, str]:
    row = dict.fromkeys(["energy_kj", "protein_g", "fat_g", "carbs_g", "fibre_g"], "0")
    row.update(values)
    return row


# --- Conversion rules --------------------------------------------------------------------


def test_cooked_yield_conserves_dry_matter() -> None:
    # 100 g at 10 % water holds 90 g of dry matter; at 70 % water that is 300 g.
    assert cooked_yield_g(100, 10, 70) == pytest.approx(300)
    # Drying concentrates: 100 g at 80 % water dried to 20 % water weighs 25 g.
    assert cooked_yield_g(100, 80, 20) == pytest.approx(25)


@pytest.mark.parametrize(("raw", "cooked"), [(100, 70), (10, 100), (-1, 70)])
def test_cooked_yield_rejects_impossible_moisture(raw: float, cooked: float) -> None:
    with pytest.raises(ValueError):
        cooked_yield_g(100, raw, cooked)


def test_local_names_keeps_hindi_and_english_only() -> None:
    field = "A. Rohor dail; B., Kash., H. Arhar dal; E. Pigeon pea; Tam. Tuvaramparuppu."
    assert local_names(field) == ["Arhar dal", "Pigeon pea"]
    assert local_names("H. Chawal; Tam. Arisi.") == ["Chawal"]
    assert local_names("[Place of collection: Bengaluru]") == []
    assert local_names("") == []


def test_energy_check_flags_rows_that_disagree_with_their_macros() -> None:
    # 10 g protein, 70 g carbs, 2 g fat, 3 g fibre = 1458 kJ with the IFCT factors.
    consistent = _row(energy_kj="1450", protein_g="10", carbs_g="70", fat_g="2", fibre_g="3")
    wrong = {**consistent, "energy_kj": "900"}
    assert not ifct_energy_mismatch(consistent)
    assert ifct_energy_mismatch(wrong)
    # Small absolute differences are tolerated even when the relative one is large.
    tiny = _row(energy_kj="60", protein_g="1", carbs_g="1")  # 34 kJ from macros
    assert not ifct_energy_mismatch(tiny)
    # No energy listed (oils) is not a mismatch: it is computed from fat instead.
    assert not ifct_energy_mismatch(_row(fat_g="100"))


def test_every_flagged_ifct_row_is_left_out(by_slug: dict[str, build.FoodRecord]) -> None:
    flagged = [code for code, row in ifct_rows().items() if ifct_energy_mismatch(row)]
    assert flagged  # the published table has a few such rows
    for code in flagged + list(IFCT_EXCLUDED):
        assert f"ifct-{code.lower()}" not in by_slug


# --- Published values carried through ----------------------------------------------------


def test_ifct_values_come_from_the_table(by_slug: dict[str, build.FoodRecord]) -> None:
    rice = by_slug["ifct-a015"]  # IFCT 2017 A015: 1491 kJ, 7.94 g protein, 78.24 g carbs
    assert rice.source == IFCT_SOURCE
    assert rice.source_ref == "A015"
    assert rice.per_100g.kcal == pytest.approx(round(1491 / KJ_PER_KCAL, 1))
    assert rice.per_100g.protein_g == 7.94
    assert rice.per_100g.carbs_g == 78.24
    assert rice.sodium_mg == pytest.approx(2.34)  # 0.00234 g in the table
    assert "chawal" in (rice.search_aliases or "")


def test_oil_energy_is_computed_from_fat(by_slug: dict[str, build.FoodRecord]) -> None:
    oil = by_slug["ifct-t005"]
    assert oil.per_100g.kcal == pytest.approx(round(37 * 100 / KJ_PER_KCAL, 1))
    assert oil.notes and "37 kJ/g" in oil.notes


def test_usda_foods_fill_gaps_with_their_ndb_number(by_slug: dict[str, build.FoodRecord]) -> None:
    curd = by_slug["usda-01116"]
    assert curd.source == USDA_SOURCE
    assert curd.source_ref == "NDB 01116"
    assert "dahi" in (curd.search_aliases or "")
    soya = by_slug["usda-16117"]
    assert soya.notes and "defatted soy flour" in soya.notes


def test_allergens_follow_the_food_identity(by_slug: dict[str, build.FoodRecord]) -> None:
    assert Allergen.MILK in by_slug["ifct-l003"].allergens  # paneer
    assert Allergen.MILK in by_slug["ifct-t013"].allergens  # ghee
    assert Allergen.PEANUT in by_slug["ifct-t005"].allergens  # groundnut oil
    assert Allergen.GLUTEN in by_slug["ifct-a019"].allergens  # atta
    assert Allergen.SHELLFISH in by_slug["ifct-s008"].allergens  # prawns
    assert by_slug["ifct-a015"].allergens == frozenset()


def test_cooked_dishes_spread_raw_nutrients_over_the_cooked_weight(
    by_slug: dict[str, build.FoodRecord],
) -> None:
    raw = by_slug["ifct-a015"]
    rice = by_slug["dish-rice-white-cooked"]
    assert rice.kind is FoodKind.RECIPE
    assert rice.preparation is PreparationState.COOKED
    assert rice.recipe is not None
    assert rice.recipe.ingredient_slug == "ifct-a015"
    factor = rice.recipe.ingredient_g / rice.recipe.total_yield_g
    assert rice.per_100g.kcal == pytest.approx(raw.per_100g.kcal * factor, abs=0.1)
    assert rice.per_100g.protein_g == pytest.approx(raw.per_100g.protein_g * factor, abs=0.01)
    assert rice.price is None  # a dish's cost comes from its ingredients
    assert "20445" in rice.source_ref


@pytest.mark.parametrize("spec", RECIPES, ids=lambda spec: spec.key)
def test_every_dish_has_a_plausible_yield(
    spec: RecipeSpec, by_slug: dict[str, build.FoodRecord]
) -> None:
    dish = by_slug[f"dish-{spec.key}"]
    assert dish.recipe is not None
    # Boiled grains and pulses weigh two to six times their dry weight.
    assert 200 <= dish.recipe.total_yield_g <= 600


# --- Catalog rules -----------------------------------------------------------------------


def test_catalog_counts_and_provenance() -> None:
    records = build_catalog()
    assert len(records) == 525
    assert sum(record.kind is FoodKind.RECIPE for record in records) == len(RECIPES)
    assert {record.category for record in records} <= {slug for slug, _, _ in CATEGORIES}
    for record in records:
        assert record.source and record.source_ref, record.slug


def test_names_and_slugs_are_unique() -> None:
    records = build_catalog()
    assert len({record.slug for record in records}) == len(records)
    assert len({record.name.lower() for record in records}) == len(records)


def test_every_curated_food_and_price_is_in_the_catalog(
    by_slug: dict[str, build.FoodRecord],
) -> None:
    for key in CURATED:
        source, code = key.split(":")
        assert f"{source}-{code.lower()}" in by_slug, key
        assert by_slug[f"{source}-{code.lower()}"].is_common
    assert set(prices()) <= set(CURATED)
    for estimate in prices().values():
        assert estimate.price_inr > 0 and estimate.quantity_g > 0 and estimate.unit_label


def test_diet_classes(by_slug: dict[str, build.FoodRecord]) -> None:
    assert by_slug["ifct-a015"].diet_class is DietPreference.VEGAN
    assert by_slug["ifct-l003"].diet_class is DietPreference.VEGETARIAN
    assert by_slug["ifct-s008"].diet_class is DietPreference.NON_VEGETARIAN


def test_check_rejects_rule_breaking_records(by_slug: dict[str, build.FoodRecord]) -> None:
    rice = by_slug["ifct-a015"]
    with pytest.raises(CatalogError, match="duplicate name"):
        build._check([rice, replace(rice, slug="other", name="RICE, RAW, MILLED")])
    with pytest.raises(CatalogError, match="kcal"):
        build._check([replace(rice, per_100g=replace(rice.per_100g, kcal=950))])
    with pytest.raises(CatalogError, match="101"):
        build._check([replace(rice, per_100g=replace(rice.per_100g, fat_g=30))])
