"""Food prices for one user: their own price for a food where they set one, else the
FitPlanner estimate. Every cost in the app (calculator, recipes, diet plans, value rankings)
goes through a PriceBook, so a user's prices apply everywhere at once.

Prices are estimates, never market data (brief §7). Users override them per system food;
for their own custom foods they edit the food's price instead, and a dish's cost always
comes from its ingredients.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.calculators.nutrition import cost_for
from app.core.enums import FoodKind
from app.core.exceptions import DomainValidationError, NotFoundError
from app.data.foods.build import PRICE_BASIS
from app.models import FoodItem, User, UserFoodPrice

OWN_FOOD_BASIS = "Your estimate"
USER_PRICE_BASIS = "Your price"
INGREDIENT_PRICE_BASIS = "Sum of the ingredients' estimated prices"
_MAX_RECIPE_DEPTH = 10


class PriceBook:
    """Cost per 100 g of any food for one user. Build it once per request."""

    def __init__(self, overrides: dict[int, tuple[float, float]] | None = None) -> None:
        # food id -> (price_inr, price_quantity_g)
        self._overrides = overrides or {}

    @classmethod
    def for_user(cls, db: Session, user: User) -> PriceBook:
        rows = db.scalars(select(UserFoodPrice).where(UserFoodPrice.user_id == user.id))
        return cls({row.food_item_id: (row.price_inr, row.price_quantity_g) for row in rows})

    def override(self, food_id: int) -> tuple[float, float] | None:
        return self._overrides.get(food_id)

    def price(self, food: FoodItem) -> tuple[float, float] | None:
        """(price_inr, quantity_g) used for a food with a price of its own."""
        own = self._overrides.get(food.id)
        if own is not None:
            return own
        if food.price_inr is not None and food.price_quantity_g is not None:
            return food.price_inr, food.price_quantity_g
        return None

    def per_100g(self, food: FoodItem, _depth: int = 0) -> float | None:
        """Estimated cost of 100 g: the food's price, or for a dish the sum of its
        ingredients' costs spread over the cooked weight. None when any price is missing."""
        price = self.price(food)
        if price is not None:
            return cost_for(100, *price)
        recipe = food.recipe
        if recipe is None or _depth >= _MAX_RECIPE_DEPTH:
            return None
        total = 0.0
        for ingredient in recipe.ingredients:
            per_100g = self.per_100g(ingredient.food_item, _depth + 1)
            if per_100g is None:
                return None
            total += per_100g * ingredient.quantity_g / 100
        return total * 100 / recipe.total_yield_g

    def basis(self, food: FoodItem) -> str:
        if food.id in self._overrides:
            return USER_PRICE_BASIS
        if food.price_inr is None:
            return INGREDIENT_PRICE_BASIS
        return PRICE_BASIS if food.owner_id is None else OWN_FOOD_BASIS


NO_PRICES = PriceBook()


# --- The user's own prices -------------------------------------------------------------


def list_prices(db: Session, user: User) -> list[UserFoodPrice]:
    return list(
        db.scalars(
            select(UserFoodPrice)
            .where(UserFoodPrice.user_id == user.id)
            .options(
                selectinload(UserFoodPrice.food_item).options(
                    selectinload(FoodItem.category), selectinload(FoodItem.allergens)
                )
            )
            .order_by(UserFoodPrice.updated_at.desc(), UserFoodPrice.food_item_id)
        )
    )


def _priceable_food(db: Session, food_id: int) -> FoodItem:
    """A system food that has a price of its own. Other users' foods do not exist here."""
    food = db.scalar(
        select(FoodItem)
        .where(FoodItem.id == food_id, FoodItem.owner_id.is_(None), FoodItem.is_active.is_(True))
        .options(selectinload(FoodItem.category), selectinload(FoodItem.allergens))
    )
    if food is None:
        raise NotFoundError(
            "Food not found. For your own foods, change the price on the food itself."
        )
    if food.kind is FoodKind.RECIPE:
        raise DomainValidationError(
            "A dish's cost comes from its ingredients. Set the price of the ingredients instead."
        )
    return food


def set_price(
    db: Session, user: User, food_id: int, price_inr: float, quantity_g: float
) -> UserFoodPrice:
    food = _priceable_food(db, food_id)
    row = db.get(UserFoodPrice, (user.id, food.id))
    if row is None:
        row = UserFoodPrice(user_id=user.id, food_item_id=food.id)
        db.add(row)
    row.price_inr = price_inr
    row.price_quantity_g = quantity_g
    db.commit()
    db.refresh(row)
    row.food_item = food
    return row


def delete_price(db: Session, user: User, food_id: int) -> None:
    row = db.get(UserFoodPrice, (user.id, food_id))
    if row is None:
        raise NotFoundError("You have not set a price for this food.")
    db.delete(row)
    db.commit()
