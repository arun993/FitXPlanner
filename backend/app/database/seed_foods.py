"""Load the food catalog (IFCT 2017, USDA SR28 and computed dishes) into the database.

Idempotent: foods are matched by slug, so running it again only applies changes. System
foods that leave the catalog are deactivated, never deleted, because diaries and plans may
still refer to them. Users' recipes that use a changed food are recomputed.

    python -m app.database.seed_foods
"""

import logging
from dataclasses import dataclass
from typing import Any

from sqlalchemy import Numeric, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.enums import FoodKind
from app.core.logging import configure_logging
from app.data.foods.build import FoodRecord, build_catalog
from app.data.foods.catalog import CATEGORIES
from app.database.session import get_session_factory
from app.models import FoodAllergen, FoodCategory, FoodItem, Recipe, RecipeIngredient
from app.services import recipe_service

logger = logging.getLogger(__name__)


@dataclass
class SeedReport:
    created: int = 0
    updated: int = 0
    unchanged: int = 0
    deactivated: int = 0
    user_recipes_recomputed: int = 0


def _assign(target: Any, values: dict[str, Any]) -> bool:
    """Set attributes that differ; return True if anything changed.

    Floats are first rounded to the column's scale (what the database stores), so a value
    read back from the database compares equal to the catalog value on the next run.
    """
    columns = target.__table__.c
    changed = False
    for name, value in values.items():
        column_type = columns[name].type
        if isinstance(value, float) and isinstance(column_type, Numeric):
            value = round(value, column_type.scale or 0)
        if getattr(target, name) != value:
            setattr(target, name, value)
            changed = True
    return changed


def _food_values(record: FoodRecord, category_id: int) -> dict[str, Any]:
    n = record.per_100g
    price = record.price
    return {
        "name": record.name,
        "search_aliases": record.search_aliases,
        "category_id": category_id,
        "owner_id": None,
        "kind": record.kind,
        "diet_class": record.diet_class,
        "preparation": record.preparation,
        "meal_role": record.meal_role,
        "serving_unit": record.serving_unit,
        "serving_size_g": record.serving_size_g,
        "kcal_per_100g": n.kcal,
        "protein_per_100g": n.protein_g,
        "carbs_per_100g": n.carbs_g,
        "fat_per_100g": n.fat_g,
        "fibre_per_100g": n.fibre_g,
        "sugar_per_100g": record.sugar_g,
        "sodium_mg_per_100g": record.sodium_mg,
        "calcium_mg_per_100g": record.calcium_mg,
        "iron_mg_per_100g": record.iron_mg,
        "price_inr": price.price_inr if price else None,
        "price_quantity_g": price.quantity_g if price else None,
        "price_unit_label": price.unit_label if price else None,
        "source": record.source,
        "source_ref": record.source_ref,
        "notes": record.notes,
        "is_common": record.is_common,
        "is_active": True,
    }


def seed_foods(db: Session) -> SeedReport:
    report = SeedReport()
    records = build_catalog()

    categories = {category.slug: category for category in db.scalars(select(FoodCategory))}
    for position, (slug, name, description) in enumerate(CATEGORIES):
        category = categories.get(slug) or FoodCategory(slug=slug)
        _assign(category, {"name": name, "description": description, "sort_order": position})
        db.add(category)
        categories[slug] = category
    db.flush()

    existing = {
        food.slug: food
        for food in db.scalars(
            select(FoodItem)
            .where(FoodItem.owner_id.is_(None))
            .options(selectinload(FoodItem.allergens), selectinload(FoodItem.recipe))
        )
    }
    by_slug: dict[str, FoodItem] = {}
    changed_foods: list[FoodItem] = []
    # Base foods first: dishes refer to them as ingredients.
    for record in sorted(records, key=lambda r: r.kind is FoodKind.RECIPE):
        food = existing.get(record.slug)
        created = food is None
        if food is None:
            food = FoodItem(slug=record.slug)
            db.add(food)
        changed = _assign(food, _food_values(record, categories[record.category].id))

        current = {row.allergen for row in food.allergens}
        if current != record.allergens:
            wanted_allergens = sorted(record.allergens)
            food.allergens = [FoodAllergen(allergen=allergen) for allergen in wanted_allergens]
            changed = True
        db.flush()

        if record.recipe:
            spec = record.recipe
            recipe = food.recipe or Recipe(food_item=food)
            ingredient_id = by_slug[spec.ingredient_slug].id
            recipe_values = {
                "total_yield_g": spec.total_yield_g,
                "servings": 1,
                "instructions": spec.instructions,
            }
            recipe_changed = _assign(recipe, recipe_values)
            wanted = [(ingredient_id, round(spec.ingredient_g, 1))]
            have = [(row.food_item_id, row.quantity_g) for row in recipe.ingredients]
            if have != wanted:
                recipe.ingredients = [
                    RecipeIngredient(food_item_id=food_id, quantity_g=grams, position=index)
                    for index, (food_id, grams) in enumerate(wanted)
                ]
                recipe_changed = True
            db.add(recipe)
            changed = changed or recipe_changed

        by_slug[record.slug] = food
        if created:
            report.created += 1
        elif changed:
            report.updated += 1
            changed_foods.append(food)
        else:
            report.unchanged += 1

    for slug, food in existing.items():
        if slug not in by_slug and food.is_active:
            food.is_active = False
            report.deactivated += 1

    db.flush()
    for food in changed_foods:
        report.user_recipes_recomputed += recipe_service.refresh_dependents(db, food)
    db.commit()
    return report


def main() -> SeedReport:
    configure_logging(get_settings().log_level)
    with get_session_factory()() as db:
        report = seed_foods(db)
    logger.info(
        "Food catalog: %d created, %d updated, %d unchanged, %d deactivated; "
        "%d user recipes recomputed",
        report.created,
        report.updated,
        report.unchanged,
        report.deactivated,
        report.user_recipes_recomputed,
    )
    return report


if __name__ == "__main__":
    main()
