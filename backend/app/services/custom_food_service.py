"""The user's own custom foods: values typed in from a label or another source.

The calories are checked against the macronutrients (app/schemas/food.py). Editing a food
recomputes the user's recipes that use it.
"""

from sqlalchemy.orm import Session

from app.core.enums import FoodKind
from app.models import FoodAllergen, FoodCategory, FoodItem, User
from app.schemas.food import CustomFoodInput
from app.services import food_service, recipe_service

CUSTOM_SOURCE = "Your entry"


def _apply_custom(food: FoodItem, body: CustomFoodInput, category: FoodCategory) -> None:
    n = body.per_100g
    food.name = body.name
    food.category = category
    food.diet_class = body.diet_class
    food.preparation = body.preparation
    food.meal_role = body.meal_role
    food.serving_unit = body.serving_unit
    food.serving_size_g = body.serving_size_g
    food.kcal_per_100g = n.kcal
    food.protein_per_100g = n.protein_g
    food.carbs_per_100g = n.carbs_g
    food.fat_per_100g = n.fat_g
    food.fibre_per_100g = n.fibre_g
    food.sugar_per_100g = n.sugar_g
    food.sodium_mg_per_100g = n.sodium_mg
    food.calcium_mg_per_100g = n.calcium_mg
    food.iron_mg_per_100g = n.iron_mg
    food.price_inr = body.price_inr
    food.price_quantity_g = body.price_quantity_g
    food.price_unit_label = body.price_unit_label if body.price_inr is not None else None
    food.source = CUSTOM_SOURCE
    food.source_ref = body.source_ref
    food.notes = body.notes
    kept = [row for row in food.allergens if row.allergen in body.allergens]
    kept_names = {row.allergen for row in kept}
    food.allergens = kept + [
        FoodAllergen(allergen=allergen) for allergen in body.allergens if allergen not in kept_names
    ]


def create_custom_food(db: Session, user: User, body: CustomFoodInput) -> FoodItem:
    category = food_service.category_by_slug(db, body.category_slug)
    food_service.check_room_and_name(db, user, body.name)
    food = FoodItem(owner_id=user.id, kind=FoodKind.CUSTOM, source=CUSTOM_SOURCE, is_common=False)
    _apply_custom(food, body, category)
    db.add(food)
    db.commit()
    return food_service.get_visible_food(db, user, food.id)


def update_custom_food(db: Session, user: User, food_id: int, body: CustomFoodInput) -> FoodItem:
    food = food_service.own_food(db, user, food_id, FoodKind.CUSTOM)
    category = food_service.category_by_slug(db, body.category_slug)
    food_service.check_room_and_name(db, user, body.name, current=food)
    _apply_custom(food, body, category)
    db.flush()
    recipe_service.refresh_dependents(db, food)
    db.commit()
    return food_service.get_visible_food(db, user, food.id)


def delete_custom_food(db: Session, user: User, food_id: int) -> None:
    food_service.deactivate_own_food(
        db, user, food_service.own_food(db, user, food_id, FoodKind.CUSTOM)
    )
