"""The calorie calculator: nutrients and estimated cost for chosen foods and quantities.

Every value is the food's stored per-100 g composition multiplied by the grams (brief §8).
"""

from sqlalchemy.orm import Session

from app.calculators.nutrition import Nutrients, amount_for, nutrients_for
from app.core.exceptions import DomainValidationError
from app.models import FoodItem, User
from app.schemas.food import (
    CalculatedFood,
    FoodCalculationRequest,
    FoodCalculationResponse,
    ItemCost,
    NutrientAmounts,
)
from app.services import food_service
from app.services.price_service import PriceBook

# Optional nutrients: response field -> food_items column.
_OPTIONAL = {
    "sugar_g": "sugar_per_100g",
    "sodium_mg": "sodium_mg_per_100g",
    "calcium_mg": "calcium_mg_per_100g",
    "iron_mg": "iron_mg_per_100g",
}


def _amounts(food: FoodItem, quantity_g: float) -> NutrientAmounts:
    core = nutrients_for(
        Nutrients(
            kcal=food.kcal_per_100g,
            protein_g=food.protein_per_100g,
            carbs_g=food.carbs_per_100g,
            fat_g=food.fat_per_100g,
            fibre_g=food.fibre_per_100g,
        ),
        quantity_g,
    ).rounded()
    optional = {
        field: amount_for(getattr(food, column), quantity_g) for field, column in _OPTIONAL.items()
    }
    return NutrientAmounts(
        kcal=core.kcal,
        protein_g=core.protein_g,
        carbs_g=core.carbs_g,
        fat_g=core.fat_g,
        fibre_g=core.fibre_g,
        **{field: None if value is None else round(value, 2) for field, value in optional.items()},
    )


def calculate(db: Session, user: User, body: FoodCalculationRequest) -> FoodCalculationResponse:
    foods = food_service.visible_foods_by_id(db, user, {item.food_id for item in body.items})
    missing = [
        {"field": f"body.items.{index}.food_id", "message": "Food not found"}
        for index, item in enumerate(body.items)
        if item.food_id not in foods
    ]
    if missing:
        raise DomainValidationError("Some of the chosen foods were not found.", details=missing)

    prices = PriceBook.for_user(db, user)
    items: list[CalculatedFood] = []
    for item in body.items:
        food = foods[item.food_id]
        if item.quantity_g is not None:
            quantity_g = item.quantity_g
        else:
            quantity_g = (item.servings or 0) * food.serving_size_g
        per_100g_cost = prices.per_100g(food)
        cost = None
        if per_100g_cost is not None:
            cost = ItemCost(
                inr=round(per_100g_cost * quantity_g / 100, 2),
                basis=prices.basis(food),
            )
        items.append(
            CalculatedFood(
                food=food_service.to_summary(food, user),
                source_ref=food.source_ref,
                notes=food.notes,
                quantity_g=round(quantity_g, 1),
                servings=round(quantity_g / food.serving_size_g, 2),
                nutrients=_amounts(food, quantity_g),
                cost=cost,
            )
        )

    total: dict[str, float | None] = {}
    for field in NutrientAmounts.model_fields:
        values = [getattr(item.nutrients, field) for item in items]
        known = [value for value in values if value is not None]
        total[field] = round(sum(known), 2) if known else None
    priced = [item.cost.inr for item in items if item.cost is not None]
    return FoodCalculationResponse(
        items=items,
        total=NutrientAmounts.model_validate(total),
        incomplete_nutrients=[
            field
            for field in _OPTIONAL
            if any(getattr(item.nutrients, field) is None for item in items)
        ],
        total_cost_inr=round(sum(priced), 2) if priced else None,
        unpriced_food_ids=[item.food.id for item in items if item.cost is None],
    )
