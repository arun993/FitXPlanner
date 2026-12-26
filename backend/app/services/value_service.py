"""Foods ranked by value for money: protein per ₹ and energy per ₹, with the user's prices.

The ranking answers "what gives me the most protein for my money?" (brief §7: soya chunks,
milk, curd, paneer, dal, chana, peanuts, rice, roti, seasonal fruit). It lists foods to buy,
so cooked dishes are left out (their raw foods are listed). The protein ranking covers
protein foods and dairy; the energy ranking leaves out oils, sugar and spices, which are
cheap calories but not a meal.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.calculators.budget import Metric, rank_by_value
from app.core.enums import FoodKind, MealRole
from app.models import FoodItem, User
from app.schemas.food import FoodValueItem, FoodValuePage
from app.services import food_service
from app.services.diet_service import Eater, food_value
from app.services.price_service import PriceBook

# Protein ranking: protein foods and dairy (cheap cereals have protein too, but they are
# the staple, not the protein source of a meal).
PROTEIN_ROLES = (MealRole.PROTEIN, MealRole.DAIRY)
ENERGY_ROLES = (MealRole.STAPLE, MealRole.PROTEIN, MealRole.DAIRY, MealRole.FRUIT)
NOTE = "Using your prices where you set them; other prices are FitPlanner estimates."


def best_value(db: Session, user: User, metric: Metric, limit: int) -> FoodValuePage:
    eater = Eater.of(user) if user.profile is not None else None
    prices = PriceBook.for_user(db, user)
    foods = db.scalars(
        select(FoodItem)
        .where(
            FoodItem.is_active.is_(True),
            FoodItem.kind != FoodKind.RECIPE,
            (FoodItem.owner_id.is_(None) & FoodItem.is_common.is_(True))
            | (FoodItem.owner_id == user.id),
        )
        .options(selectinload(FoodItem.category), selectinload(FoodItem.allergens))
    )
    eligible = {
        food.id: food
        for food in foods
        if (eater is None or eater.can_eat(food))
        and food.meal_role in (PROTEIN_ROLES if metric is Metric.PROTEIN else ENERGY_ROLES)
    }
    ranked = rank_by_value((food_value(food, prices) for food in eligible.values()), metric)
    items = []
    for value, per_rupee in ranked[:limit]:
        food = eligible[value.key]
        items.append(
            FoodValueItem(
                food=food_service.to_summary(food, user),
                cost_per_100g_inr=round((value.cost_inr or 0) * 100, 2),
                per_rupee=round(per_rupee, 3),
                is_your_price=prices.override(food.id) is not None,
            )
        )
    return FoodValuePage(metric=metric.value, items=items, note=NOTE)
