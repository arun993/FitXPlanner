"""Turn the published tables and the catalog into the food records FitPlanner stores.

Pure functions over the committed CSV files (standard library, app.core.enums and the
nutrition calculator only), so every conversion rule is unit-tested without a database.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from app.calculators.nutrition import Ingredient, Nutrients, recipe_composition
from app.core.enums import Allergen, DietPreference, FoodKind, MealRole, PreparationState
from app.data.foods.catalog import (
    CURATED,
    ENERGY_CHECK_MIN_KJ,
    ENERGY_CHECK_TOLERANCE,
    IFCT_EXCLUDED,
    IFCT_EXTRA_ALLERGENS,
    IFCT_GROUP_RULES,
    RECIPES,
    USDA_FOODS,
    RecipeSpec,
)

DATA_DIR = Path(__file__).parent
KJ_PER_KCAL = 4.184
# IFCT 2017 energy conversion factors, kJ per gram (@ifct2017/energies).
IFCT_KJ_PER_G = {"protein": 17, "fat": 37, "carbs": 17, "fibre": 8}

RAW = PreparationState.RAW
IFCT_SOURCE = "IFCT 2017 (ICMR-NIN)"
USDA_SOURCE = "USDA SR28"
RECIPE_SOURCE = "FitPlanner recipe"

# Shown with every system price. Prices are estimates and never market data (brief §7).
PRICE_BASIS = "FitPlanner estimate of typical Indian retail prices (December 2026)"


@dataclass(frozen=True)
class PriceEstimate:
    price_inr: float
    quantity_g: float
    unit_label: str


@dataclass(frozen=True)
class RecipeRecord:
    ingredient_slug: str
    ingredient_g: float
    total_yield_g: float
    instructions: str


@dataclass(frozen=True)
class FoodRecord:
    slug: str
    name: str
    search_aliases: str | None
    category: str
    kind: FoodKind
    diet_class: DietPreference
    preparation: PreparationState
    meal_role: MealRole
    serving_unit: str
    serving_size_g: float
    per_100g: Nutrients
    sugar_g: float | None
    sodium_mg: float | None
    calcium_mg: float | None
    iron_mg: float | None
    water_g: float | None
    allergens: frozenset[Allergen]
    source: str
    source_ref: str
    notes: str | None
    is_common: bool
    price: PriceEstimate | None = None
    recipe: RecipeRecord | None = None


class CatalogError(ValueError):
    """The catalog refers to a row that does not exist or breaks a data rule."""


def _num(value: str) -> float | None:
    value = value.strip()
    return float(value) if value else None


def _read(name: str) -> list[dict[str, str]]:
    with (DATA_DIR / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


@cache
def ifct_rows() -> dict[str, dict[str, str]]:
    return {row["code"]: row for row in _read("ifct2017.csv")}


@cache
def usda_rows() -> dict[str, dict[str, str]]:
    return {row["ndb_no"]: row for row in _read("usda_sr28.csv")}


@cache
def prices() -> dict[str, PriceEstimate]:
    return {
        row["food"]: PriceEstimate(
            float(row["price_inr"]), float(row["quantity_g"]), row["unit_label"]
        )
        for row in _read("prices.csv")
    }


def ifct_energy_from_macros_kj(row: dict[str, str]) -> float:
    return sum(factor * (_num(row[f"{part}_g"]) or 0) for part, factor in IFCT_KJ_PER_G.items())


def ifct_energy_mismatch(row: dict[str, str]) -> bool:
    """True when the published energy disagrees with the row's own macros (see catalog)."""
    reported = _num(row["energy_kj"]) or 0
    if reported == 0:
        return False  # oils: no energy listed, derived from fat instead
    difference = abs(ifct_energy_from_macros_kj(row) - reported)
    return difference > ENERGY_CHECK_MIN_KJ and difference / reported > ENERGY_CHECK_TOLERANCE


def local_names(lang: str, languages: tuple[str, ...] = ("H", "E")) -> list[str]:
    """Hindi ("H.") and English ("E.") names from IFCT's local-name field, for search.

    Entries look like "H. Chawal; Tam. Arisi" and languages may share a name:
    "B., Kash., H. Arhar dal".
    """
    names: list[str] = []
    for part in re.split(r";\s*", lang):
        match = re.match(r"((?:[A-Za-z]+\.?,\s*)*[A-Za-z]+)\.\s*(.+)", part.strip())
        if not match:
            continue
        codes = {code.strip(" .") for code in match.group(1).split(",")}
        if codes & set(languages):
            names += [name.strip(" .") for name in match.group(2).split(",") if name.strip(" .")]
    return names


def _aliases(*groups: tuple[str, ...] | list[str], name: str) -> str | None:
    seen: list[str] = []
    for group in groups:
        for alias in group:
            alias = alias.strip().lower()
            if alias and alias != name.lower() and alias not in seen:
                seen.append(alias)
    text = ", ".join(seen)
    while len(text) > 255:  # search_aliases column length: drop the last alias
        seen.pop()
        text = ", ".join(seen)
    return text or None


def _grams_to_mg(value: str) -> float | None:
    """IFCT lists sodium, calcium and iron in grams per 100 g."""
    grams = _num(value)
    return None if grams is None else round(grams * 1000, 2)


def _ifct_record(code: str, row: dict[str, str]) -> FoodRecord:
    rule = IFCT_GROUP_RULES[row["group"]]
    curated = CURATED.get(f"ifct:{code}")
    allergens = rule.allergens | IFCT_EXTRA_ALLERGENS.get(code, frozenset())
    energy_kj = _num(row["energy_kj"]) or 0
    notes = None
    if energy_kj == 0 and (_num(row["fat_g"]) or 0) > 0:
        energy_kj = ifct_energy_from_macros_kj(row)
        notes = (
            "Energy computed from fat with the IFCT 2017 factor (37 kJ/g); the table lists none."
        )
    name = (curated.name if curated and curated.name else row["name"]).strip()
    serving = curated.serving if curated and curated.serving else ("g", 100.0)
    return FoodRecord(
        slug=f"ifct-{code.lower()}",
        name=name,
        search_aliases=_aliases(
            curated.aliases if curated else (), local_names(row["local_names"]), name=name
        ),
        category=(curated.category if curated and curated.category else rule.category),
        kind=FoodKind.BASE,
        diet_class=(curated.diet if curated and curated.diet else rule.diet),
        preparation=(
            curated.preparation if curated and curated.preparation else PreparationState.RAW
        ),
        meal_role=(curated.role if curated and curated.role else rule.role),
        serving_unit=serving[0],
        serving_size_g=serving[1],
        per_100g=Nutrients(
            kcal=energy_kj / KJ_PER_KCAL,
            protein_g=_num(row["protein_g"]) or 0,
            carbs_g=_num(row["carbs_g"]) or 0,
            fat_g=_num(row["fat_g"]) or 0,
            fibre_g=_num(row["fibre_g"]) or 0,
        ).rounded(),
        sugar_g=_num(row["sugar_g"]),
        sodium_mg=_grams_to_mg(row["sodium_g"]),
        calcium_mg=_grams_to_mg(row["calcium_g"]),
        iron_mg=_grams_to_mg(row["iron_g"]),
        water_g=_num(row["water_g"]),
        allergens=curated.allergens if curated and curated.allergens is not None else allergens,
        source=IFCT_SOURCE,
        source_ref=code,
        notes=(curated.note if curated and curated.note else notes),
        is_common=curated is not None,
        price=prices().get(f"ifct:{code}"),
    )


def _usda_record(ndb: str) -> FoodRecord:
    row = usda_rows()[ndb]
    curated = CURATED[f"usda:{ndb}"]
    if not (curated.name and curated.category and curated.diet and curated.role):
        raise CatalogError(f"usda:{ndb} needs a name, category, diet and role in the catalog")
    serving = curated.serving or ("g", 100.0)
    return FoodRecord(
        slug=f"usda-{ndb}",
        name=curated.name,
        search_aliases=_aliases(curated.aliases, name=curated.name),
        category=curated.category,
        kind=FoodKind.BASE,
        diet_class=curated.diet,
        preparation=curated.preparation or PreparationState.RAW,
        meal_role=curated.role,
        serving_unit=serving[0],
        serving_size_g=serving[1],
        per_100g=Nutrients(
            kcal=_num(row["energy_kcal"]) or 0,
            protein_g=_num(row["protein_g"]) or 0,
            carbs_g=_num(row["carbs_g"]) or 0,
            fat_g=_num(row["fat_g"]) or 0,
            fibre_g=_num(row["fibre_g"]) or 0,
        ).rounded(),
        sugar_g=_num(row["sugar_g"]),
        sodium_mg=_num(row["sodium_mg"]),
        calcium_mg=_num(row["calcium_mg"]),
        iron_mg=_num(row["iron_mg"]),
        water_g=_num(row["water_g"]),
        allergens=curated.allergens or frozenset(),
        source=USDA_SOURCE,
        source_ref=f"NDB {ndb}",
        notes=curated.note,
        is_common=True,
        price=prices().get(f"usda:{ndb}"),
    )


def cooked_yield_g(raw_g: float, raw_water_g: float, cooked_water_g: float) -> float:
    """Cooked weight of `raw_g` grams, assuming cooking adds or removes only water:
    dry matter is conserved, so raw × (100 − raw water %) = cooked × (100 − cooked water %)."""
    if not 0 <= raw_water_g < 100 or not 0 <= cooked_water_g < 100:
        raise ValueError("moisture must be between 0 and 100 g per 100 g")
    return raw_g * (100 - raw_water_g) / (100 - cooked_water_g)


def _spread(per_100g_raw: float | None, raw_g: float, total_yield_g: float) -> float | None:
    """Amount per 100 g of a dish made from `raw_g` of one ingredient."""
    if per_100g_raw is None:
        return None
    return round(per_100g_raw * raw_g / total_yield_g, 2)


def _recipe_record(spec: RecipeSpec, by_key: dict[str, FoodRecord]) -> FoodRecord:
    raw = by_key.get(spec.ingredient)
    cooked_ndb = spec.cooked_moisture_from.removeprefix("usda:")
    cooked = usda_rows().get(cooked_ndb)
    if raw is None:
        raise CatalogError(f"recipe {spec.key}: unknown ingredient {spec.ingredient}")
    if cooked is None or raw.water_g is None:
        raise CatalogError(f"recipe {spec.key}: moisture data missing")
    raw_g = 100.0
    total_yield = round(cooked_yield_g(raw_g, raw.water_g, float(cooked["water_g"])), 1)
    dish = recipe_composition([Ingredient(raw.per_100g, raw_g)], total_yield)
    serving_unit, serving_g = spec.serving or ("g", 100.0)
    return FoodRecord(
        slug=f"dish-{spec.key}",
        name=spec.name,
        search_aliases=_aliases(spec.aliases, name=spec.name),
        category="cooked-dishes",
        kind=FoodKind.RECIPE,
        diet_class=raw.diet_class,
        preparation=PreparationState.COOKED,
        meal_role=spec.role,
        serving_unit=serving_unit,
        serving_size_g=serving_g,
        per_100g=dish.per_100g.rounded(),
        # Minerals and sugar spread over the cooked weight the same way as the macros.
        sugar_g=_spread(raw.sugar_g, raw_g, total_yield),
        sodium_mg=_spread(raw.sodium_mg, raw_g, total_yield),
        calcium_mg=_spread(raw.calcium_mg, raw_g, total_yield),
        iron_mg=_spread(raw.iron_mg, raw_g, total_yield),
        water_g=float(cooked["water_g"]),
        allergens=raw.allergens,
        source=RECIPE_SOURCE,
        source_ref=f"{raw.source_ref} + moisture NDB {cooked_ndb}",
        notes=(
            f"Computed: {raw_g:.0f} g of {raw.name} ({raw.source} {raw.source_ref}) cooks to "
            f"{total_yield:.0f} g, from the moisture of the same food cooked (USDA SR28 NDB "
            f"{cooked_ndb})."
        )[:300],
        is_common=True,
        # The price stays empty: a dish's cost comes from its ingredients.
        recipe=RecipeRecord(raw.slug, raw_g, total_yield, spec.instructions),
    )


@cache
def build_catalog() -> tuple[FoodRecord, ...]:
    """Every system food, in a stable order. Raises CatalogError on inconsistent data."""
    ifct = ifct_rows()
    for key in CURATED:
        source, code = key.split(":")
        if source == "ifct" and (code not in ifct or code in IFCT_EXCLUDED):
            raise CatalogError(f"{key} is curated but missing or excluded")
        if source == "usda" and code not in usda_rows():
            raise CatalogError(f"{key} is curated but not in usda_sr28.csv")
    for key in prices():
        if key not in CURATED:
            raise CatalogError(f"price for {key}, which is not a curated food")

    by_key: dict[str, FoodRecord] = {}
    for code, row in ifct.items():
        if code in IFCT_EXCLUDED or ifct_energy_mismatch(row):
            if f"ifct:{code}" in CURATED:
                raise CatalogError(f"ifct:{code} is curated but fails the energy check")
            continue
        by_key[f"ifct:{code}"] = _ifct_record(code, row)
    for ndb in USDA_FOODS:
        by_key[f"usda:{ndb}"] = _usda_record(ndb)

    records = list(by_key.values()) + [_recipe_record(spec, by_key) for spec in RECIPES]

    _check(records)
    return tuple(records)


def _check(records: list[FoodRecord]) -> None:
    """The rules the database enforces, checked before anything is written."""
    names: dict[str, str] = {}
    for record in records:
        n = record.per_100g
        problems = [
            (0 <= n.kcal <= 900, "kcal outside 0 to 900"),
            (min(n.protein_g, n.carbs_g, n.fat_g, n.fibre_g) >= 0, "negative macronutrient"),
            (n.protein_g + n.carbs_g + n.fat_g <= 101, "macronutrients above 101 g per 100 g"),
            (record.serving_size_g > 0, "serving size must be positive"),
            (len(record.name) <= 150, "name longer than 150 characters"),
        ]
        for ok, message in problems:
            if not ok:
                raise CatalogError(f"{record.slug}: {message}")
        key = record.name.lower()
        if key in names:
            raise CatalogError(f"duplicate name {record.name!r}: {names[key]} and {record.slug}")
        names[key] = record.slug
