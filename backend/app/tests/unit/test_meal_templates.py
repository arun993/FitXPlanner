"""Meal templates refer only to catalog foods and give the planner workable limits."""

import pytest

from app.core.enums import DIET_RANK, Allergen, DietPreference, MealType
from app.data.foods.build import FoodRecord, build_catalog
from app.data.meals.templates import TEMPLATES, MealTemplate

CATALOG = {record.slug: record for record in build_catalog()}
BREAKFAST = MealType.BREAKFAST
SNACKS = (MealType.MID_MORNING_SNACK, MealType.EVENING_SNACK)
MAINS = (MealType.LUNCH, MealType.DINNER)


def priced(record: FoodRecord) -> bool:
    if record.price is not None:
        return True
    return record.recipe is not None and CATALOG[record.recipe.ingredient_slug].price is not None


def usable(template: MealTemplate, diet: DietPreference, allergies: frozenset[Allergen]) -> bool:
    def allowed(slug: str) -> bool:
        record = CATALOG[slug]
        return DIET_RANK[record.diet_class] <= DIET_RANK[diet] and not record.allergens & allergies

    return all(line.optional or any(map(allowed, line.foods)) for line in template.items)


def max_kcal(template: MealTemplate) -> float:
    return sum(CATALOG[line.foods[0]].per_100g.kcal * line.max_g / 100 for line in template.items)


def test_keys_are_unique() -> None:
    assert len({template.key for template in TEMPLATES}) == len(TEMPLATES)


@pytest.mark.parametrize("template", TEMPLATES, ids=lambda t: t.key)
def test_every_food_is_a_priced_catalog_food(template: MealTemplate) -> None:
    for line in template.items:
        for slug in line.foods:
            assert slug in CATALOG, slug
            assert priced(CATALOG[slug]), f"{slug} has no price"
    for slug, _ in template.renames:
        assert any(slug in line.foods for line in template.items)


@pytest.mark.parametrize("template", TEMPLATES, ids=lambda t: t.key)
def test_portion_limits_sit_on_their_steps(template: MealTemplate) -> None:
    for line in template.items:
        assert 0 <= line.min_g <= line.usual_g <= line.max_g and line.min_g < line.max_g
        for grams in (line.usual_g, line.max_g):
            steps = (grams - line.min_g) / line.step_g
            assert steps == pytest.approx(round(steps)), (template.key, line.foods[0])
        if line.min_g == 0:
            assert line.optional, "a side the planner may drop must be optional"


@pytest.mark.parametrize("diet", list(DietPreference))
@pytest.mark.parametrize(
    "allergies",
    [
        frozenset(),
        frozenset({Allergen.MILK}),
        frozenset({Allergen.GLUTEN}),
        frozenset({Allergen.PEANUT}),
    ],
    ids=["none", "milk", "gluten", "peanut"],
)
def test_every_meal_has_choices_for_every_diet(
    diet: DietPreference, allergies: frozenset[Allergen]
) -> None:
    for meals in ((BREAKFAST,), SNACKS, MAINS):
        options = [t for t in TEMPLATES if t.meals & set(meals) and usable(t, diet, allergies)]
        assert len(options) >= 3, (diet, sorted(allergies), meals[0])


def test_templates_reach_the_calories_of_large_meals() -> None:
    # A 2,500 kcal day in three meals asks for 1,000 kcal at lunch; most mains reach more.
    for template in TEMPLATES:
        reach = max_kcal(template)
        if template.meals & set(MAINS):
            assert reach >= 850, template.key
        elif BREAKFAST in template.meals:
            assert reach >= 450, template.key
        else:
            assert reach >= 200, template.key
