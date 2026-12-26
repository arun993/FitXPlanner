"""The user's recipes: dishes whose nutrition is computed from their ingredients.

A recipe is a food item (kind='recipe') owned by the user plus a recipes row with the
ingredients and the cooked weight. Its per-100 g values are the ingredients' nutrients
spread over the cooked weight (app/calculators/nutrition.py). They are stored on the food
item, so search and the calculator read one row, and recomputed whenever an ingredient
changes. System dishes are maintained by the food catalog seed instead.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.calculators.nutrition import (
    Ingredient,
    Nutrients,
    recipe_amount_per_100g,
    recipe_composition,
    strictest_diet,
)
from app.core.enums import FoodKind, PreparationState
from app.core.exceptions import DomainValidationError
from app.models import FoodAllergen, FoodCategory, FoodItem, Recipe, RecipeIngredient, User
from app.schemas.food import RecipeInput
from app.services import food_service

RECIPE_SOURCE = "Your recipe"
RECIPE_NOTE = "Computed from the ingredients and the cooked weight."
# The finished dish may weigh at most this many times its ingredients (oats porridge made
# with water is about 5 times the oats).
MAX_YIELD_FACTOR = 10
_MAX_DEPTH = 10

# Optional nutrients: (food_items column, decimals stored).
_OPTIONAL = {
    "sugar_per_100g": 2,
    "sodium_mg_per_100g": 1,
    "calcium_mg_per_100g": 1,
    "iron_mg_per_100g": 2,
}


def _field_error(field: str, message: str) -> DomainValidationError:
    return DomainValidationError(message, details=[{"field": f"body.{field}", "message": message}])


def _uses(food: FoodItem, target_id: int, depth: int = 0) -> bool:
    """True when `food` is, or contains at any depth, the food with id `target_id`."""
    if food.id == target_id:
        return True
    if food.recipe is None or depth >= _MAX_DEPTH:
        return False
    return any(_uses(row.food_item, target_id, depth + 1) for row in food.recipe.ingredients)


def _ingredients(
    db: Session, user: User, body: RecipeInput, current: FoodItem | None
) -> list[tuple[FoodItem, float]]:
    """The chosen foods, which must be system foods or the user's own. A recipe may keep an
    ingredient that has since left the catalog, and may use another recipe, but not one
    that already uses it (that would make each part of the other)."""
    wanted = {item.food_id for item in body.ingredients}
    foods = food_service.visible_foods_by_id(db, user, wanted)
    if current is not None and current.recipe is not None:
        for row in current.recipe.ingredients:
            foods.setdefault(row.food_item_id, row.food_item)

    details = []
    for index, item in enumerate(body.ingredients):
        field = f"body.ingredients.{index}.food_id"
        food = foods.get(item.food_id)
        if food is None:
            details.append({"field": field, "message": "Food not found"})
        elif current is not None and food.id == current.id:
            details.append({"field": field, "message": "A recipe cannot contain itself"})
        elif current is not None and _uses(food, current.id):
            details.append({"field": field, "message": f"{food.name} already uses this recipe"})
    if details:
        raise DomainValidationError("Check the ingredients.", details=details)
    return [(foods[item.food_id], item.quantity_g) for item in body.ingredients]


def _composition_values(
    ingredients: list[tuple[FoodItem, float]], total_yield_g: float
) -> dict[str, float | None]:
    raw_weight = sum(quantity for _, quantity in ingredients)
    if total_yield_g > MAX_YIELD_FACTOR * raw_weight:
        raise _field_error(
            "total_yield_g",
            f"The cooked weight can be at most {MAX_YIELD_FACTOR} times the ingredients' "
            f"weight ({raw_weight:g} g). Add the water or milk as an ingredient if you use one.",
        )
    composition = recipe_composition(
        [
            Ingredient(
                Nutrients(
                    kcal=food.kcal_per_100g,
                    protein_g=food.protein_per_100g,
                    carbs_g=food.carbs_per_100g,
                    fat_g=food.fat_per_100g,
                    fibre_g=food.fibre_per_100g,
                ),
                quantity,
            )
            for food, quantity in ingredients
        ],
        total_yield_g,
    )
    n = composition.per_100g.rounded()
    if n.kcal > 900 or n.protein_g + n.carbs_g + n.fat_g > 101:
        raise _field_error(
            "total_yield_g",
            "The cooked weight is too low for these ingredients: cooking removes water, "
            "not nutrients. Weigh the finished dish.",
        )
    values: dict[str, float | None] = {
        "kcal_per_100g": n.kcal,
        "protein_per_100g": n.protein_g,
        "carbs_per_100g": n.carbs_g,
        "fat_per_100g": n.fat_g,
        "fibre_per_100g": n.fibre_g,
    }
    for column, decimals in _OPTIONAL.items():
        amount = recipe_amount_per_100g(
            ((getattr(food, column), quantity) for food, quantity in ingredients), total_yield_g
        )
        values[column] = None if amount is None else round(amount, decimals)
    return values


def _apply_composition(
    food: FoodItem, ingredients: list[tuple[FoodItem, float]], total_yield_g: float
) -> None:
    for column, value in _composition_values(ingredients, total_yield_g).items():
        setattr(food, column, value)
    food.diet_class = strictest_diet(ingredient.diet_class for ingredient, _ in ingredients)
    allergens = {row.allergen for ingredient, _ in ingredients for row in ingredient.allergens}
    kept = [row for row in food.allergens if row.allergen in allergens]
    kept_names = {row.allergen for row in kept}
    food.allergens = kept + [
        FoodAllergen(allergen=allergen) for allergen in sorted(allergens - kept_names)
    ]


def _apply(
    food: FoodItem,
    body: RecipeInput,
    category: FoodCategory,
    ingredients: list[tuple[FoodItem, float]],
) -> None:
    _apply_composition(food, ingredients, body.total_yield_g)
    food.name = body.name
    food.category = category
    food.meal_role = body.meal_role
    food.preparation = PreparationState.COOKED
    food.serving_unit = "serving"
    food.serving_size_g = round(body.total_yield_g / body.servings, 1)
    food.source = RECIPE_SOURCE
    food.notes = RECIPE_NOTE

    recipe = food.recipe or Recipe()
    recipe.total_yield_g = body.total_yield_g
    recipe.servings = body.servings
    recipe.instructions = body.instructions
    # Keep the rows of foods that stay: replacing them would insert the new row before
    # deleting the old one and break UNIQUE (recipe_id, food_item_id).
    existing = {row.food_item_id: row for row in recipe.ingredients}
    rows = []
    for position, (ingredient, quantity) in enumerate(ingredients):
        row = existing.get(ingredient.id) or RecipeIngredient(food_item=ingredient)
        row.quantity_g = quantity
        row.position = position
        rows.append(row)
    recipe.ingredients = rows
    food.recipe = recipe


def create_recipe(db: Session, user: User, body: RecipeInput) -> FoodItem:
    category = food_service.category_by_slug(db, body.category_slug)
    food_service.check_room_and_name(db, user, body.name)
    ingredients = _ingredients(db, user, body, None)
    food = FoodItem(owner_id=user.id, kind=FoodKind.RECIPE, is_common=False)
    _apply(food, body, category, ingredients)
    db.add(food)
    db.commit()
    return food_service.get_visible_food(db, user, food.id)


def update_recipe(db: Session, user: User, food_id: int, body: RecipeInput) -> FoodItem:
    food = food_service.own_food(db, user, food_id, FoodKind.RECIPE)
    category = food_service.category_by_slug(db, body.category_slug)
    food_service.check_room_and_name(db, user, body.name, current=food)
    ingredients = _ingredients(db, user, body, food)
    _apply(food, body, category, ingredients)
    db.flush()
    refresh_dependents(db, food)
    db.commit()
    return food_service.get_visible_food(db, user, food.id)


def delete_recipe(db: Session, user: User, food_id: int) -> None:
    food = food_service.own_food(db, user, food_id, FoodKind.RECIPE)
    food_service.deactivate_own_food(db, user, food)


def refresh_dependents(db: Session, changed: FoodItem) -> int:
    """Recompute the users' active recipes that use `changed`, directly or through another
    recipe. Returns how many were recomputed."""
    seen: set[int] = set()
    pending = [changed.id]
    while pending:
        dependents = db.scalars(
            select(FoodItem)
            .join(FoodItem.recipe)
            .join(Recipe.ingredients)
            .where(
                RecipeIngredient.food_item_id.in_(pending),
                FoodItem.owner_id.is_not(None),
                FoodItem.is_active.is_(True),
            )
            .options(selectinload(FoodItem.allergens), selectinload(FoodItem.recipe))
            .distinct()
        ).all()
        pending = []
        for food in dependents:
            if food.id in seen or food.recipe is None:
                continue
            seen.add(food.id)
            rows = [(row.food_item, row.quantity_g) for row in food.recipe.ingredients]
            try:
                _apply_composition(food, rows, food.recipe.total_yield_g)
            except DomainValidationError as exc:
                raise DomainValidationError(
                    f"This change does not fit your recipe {food.name}: {exc.message}"
                ) from exc
            pending.append(food.id)
        db.flush()
    return len(seen)
