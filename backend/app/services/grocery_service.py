"""Weekly grocery lists from a diet plan, with estimated costs against the weekly budget.

A list is the plan's foods for 7 days, with dishes expanded to their raw ingredients
(`app/calculators/grocery.py`) and quantities rounded up to amounts that can be bought.
Costs of foods are worked out when the list is read, from the user's prices or FitPlanner's
estimates (D69); items the user typed in keep the cost they gave (D90). Every query is
scoped to the user; another user's list or item is reported as not found.
"""

from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.calculators.grocery import (
    DAYS_PER_WEEK,
    BuyingUnit,
    RecipeInfo,
    buy_quantity,
    buying_unit,
    grams_for,
    list_totals,
    weekly_needs,
)
from app.core.enums import GroceryUnit
from app.core.exceptions import ConflictError, DomainValidationError, NotFoundError
from app.models import DietPlan, FoodItem, GroceryItem, GroceryList, Recipe, User
from app.schemas.grocery import (
    CustomItemCreate,
    GenerateGroceryRequest,
    GroceryCategory,
    GroceryItemResponse,
    GroceryItemUpdate,
    GroceryListResponse,
    GroceryTotals,
)
from app.services import body_analysis_service, diet_service, food_service
from app.services.diet_service import COST_BASIS
from app.services.price_service import PriceBook

NO_SAVED_PLAN = "Save a diet plan first, then you can make a grocery list from it."
NO_LIST = "You have no grocery list yet."
LIST_NOT_FOUND = "Grocery list not found."
ITEM_NOT_FOUND = "Grocery item not found."
# Older weeks beyond this are deleted when a new list is made.
MAX_LISTS = 12
MAX_ITEMS = 300
UNIT_NAMES = {
    GroceryUnit.GRAM: "g",
    GroceryUnit.KILOGRAM: "kg",
    GroceryUnit.MILLILITRE: "ml",
    GroceryUnit.LITRE: "litres",
    GroceryUnit.PIECE: "pieces",
    GroceryUnit.PACK: "packs",
}


def _list_query():
    return select(GroceryList).options(
        selectinload(GroceryList.diet_plan),
        selectinload(GroceryList.items).options(
            selectinload(GroceryItem.category),
            selectinload(GroceryItem.food_item).options(
                selectinload(FoodItem.category), selectinload(FoodItem.recipe)
            ),
        ),
    )


def own_list(db: Session, user: User, list_id: int) -> GroceryList:
    found = db.scalar(
        _list_query().where(GroceryList.id == list_id, GroceryList.user_id == user.id)
    )
    if found is None:
        raise NotFoundError(LIST_NOT_FOUND)
    return found


def current_list(db: Session, user: User, week_start: date | None = None) -> GroceryList:
    """The list for `week_start`, else the list of the latest week."""
    query = _list_query().where(GroceryList.user_id == user.id)
    if week_start is not None:
        query = query.where(GroceryList.week_start == week_start)
    found = db.scalar(query.order_by(GroceryList.week_start.desc(), GroceryList.id.desc()).limit(1))
    if found is None:
        raise NotFoundError(NO_LIST)
    return found


def _buying(food: FoodItem) -> BuyingUnit:
    return buying_unit(
        food.price_unit_label, food.price_quantity_g, food.serving_unit, food.serving_size_g
    )


# --- Making a list -----------------------------------------------------------------------


def _recipes(db: Session, food_ids: set[int]) -> dict[int, RecipeInfo]:
    """Recipes of these foods and of any dish among their ingredients."""
    found: dict[int, RecipeInfo] = {}
    pending = set(food_ids)
    while pending:
        rows = db.scalars(
            select(Recipe)
            .where(Recipe.food_item_id.in_(pending))
            .options(selectinload(Recipe.ingredients))
        )
        pending = set()
        for recipe in rows:
            ingredients = tuple((row.food_item_id, row.quantity_g) for row in recipe.ingredients)
            found[recipe.food_item_id] = RecipeInfo(recipe.total_yield_g, ingredients)
            pending |= {food_id for food_id, _ in ingredients} - set(found)
    return found


def _plan(db: Session, user: User, plan_id: int | None) -> DietPlan:
    if plan_id is not None:
        return diet_service.own_plan(db, user, plan_id)
    try:
        return diet_service.current_plan(db, user, saved_only=True)
    except NotFoundError as exc:
        raise NotFoundError(NO_SAVED_PLAN) from exc


def generate(db: Session, user: User, body: GenerateGroceryRequest) -> GroceryList:
    profile = user.profile
    if profile is None:
        raise NotFoundError(body_analysis_service.NO_PROFILE)
    plan = _plan(db, user, body.diet_plan_id)
    per_day = [(row.food_item_id, row.quantity_g) for meal in plan.meals for row in meal.items]
    needs = weekly_needs(per_day, _recipes(db, {food_id for food_id, _ in per_day}))
    foods = {
        food.id: food
        for food in db.scalars(
            select(FoodItem).where(FoodItem.id.in_(needs)).options(selectinload(FoodItem.category))
        )
    }

    # Making the list again for a week keeps what you added and what you have bought.
    previous = db.scalar(
        _list_query().where(
            GroceryList.user_id == user.id, GroceryList.week_start == body.week_start
        )
    )
    bought = set()
    kept: list[GroceryItem] = []
    if previous is not None:
        bought = {item.food_item_id for item in previous.items if item.is_purchased}
        kept = [
            GroceryItem(
                name=item.name,
                category_id=item.category_id,
                quantity=item.quantity,
                unit=item.unit,
                estimated_cost_inr=item.estimated_cost_inr,
                is_purchased=item.is_purchased,
                is_custom=True,
            )
            for item in previous.items
            if item.is_custom
        ]
        db.delete(previous)
        db.flush()

    ordered = sorted(
        (foods[food_id] for food_id in needs if food_id in foods),
        key=lambda food: (food.category.sort_order, food.name.lower()),
    )
    items = []
    for food in ordered:
        quantity, unit = buy_quantity(needs[food.id], _buying(food))
        items.append(
            GroceryItem(
                food_item_id=food.id,
                category_id=food.category_id,
                name=food.name,
                quantity=quantity,
                unit=unit,
                is_purchased=food.id in bought,
                is_custom=False,
            )
        )
    for position, item in enumerate([*items, *kept]):
        item.position = position

    grocery = GroceryList(
        user_id=user.id,
        diet_plan_id=plan.id,
        name=f"Week of {body.week_start.day} {body.week_start:%B %Y}",
        week_start=body.week_start,
        weekly_budget_inr=round(profile.daily_budget_inr * DAYS_PER_WEEK, 2),
        items=[*items, *kept],
    )
    db.add(grocery)
    db.flush()
    _prune(db, user)
    db.commit()
    db.expire_all()
    return own_list(db, user, grocery.id)


def _prune(db: Session, user: User) -> None:
    lists = db.scalars(
        select(GroceryList)
        .where(GroceryList.user_id == user.id)
        .order_by(GroceryList.week_start.desc(), GroceryList.id.desc())
        .offset(MAX_LISTS)
    )
    for old in lists:
        db.delete(old)


# --- Items -------------------------------------------------------------------------------


def _own_item(db: Session, user: User, item_id: int) -> GroceryItem:
    item = db.scalar(
        select(GroceryItem)
        .join(GroceryList)
        .where(GroceryItem.id == item_id, GroceryList.user_id == user.id)
        .options(selectinload(GroceryItem.food_item))
    )
    if item is None:
        raise NotFoundError(ITEM_NOT_FOUND)
    return item


def _check_unit(item: GroceryItem, unit: GroceryUnit) -> None:
    food = item.food_item
    if food is None or item.is_custom:
        return
    units = _buying(food).units
    if unit not in units:
        allowed = " or ".join(UNIT_NAMES[u] for u in units)
        raise DomainValidationError(
            f"Give {food.name} in {allowed}.",
            details=[{"field": "body.unit", "message": f"Use {allowed}"}],
        )


def add_custom(db: Session, user: User, body: CustomItemCreate) -> GroceryItem:
    grocery = own_list(db, user, body.list_id)
    if len(grocery.items) >= MAX_ITEMS:
        raise ConflictError(f"A list can hold up to {MAX_ITEMS} items.")
    category = food_service.category_by_slug(db, body.category_slug) if body.category_slug else None
    position = max((item.position for item in grocery.items), default=-1) + 1
    item = GroceryItem(
        grocery_list_id=grocery.id,
        name=body.name,
        category_id=category.id if category else None,
        quantity=body.quantity,
        unit=body.unit,
        estimated_cost_inr=body.estimated_cost_inr,
        is_custom=True,
        position=position,
    )
    db.add(item)
    db.commit()
    return item


def update_item(db: Session, user: User, item_id: int, body: GroceryItemUpdate) -> GroceryItem:
    item = _own_item(db, user, item_id)
    if not item.is_custom:
        given = [
            field
            for field in ("name", "category_slug", "estimated_cost_inr")
            if getattr(body, field) is not None
        ]
        if given:
            raise DomainValidationError(
                "Only items you added can be renamed, moved or priced. Change the price of a "
                "food on the Your prices page.",
                details=[
                    {"field": f"body.{field}", "message": "Not for this item"} for field in given
                ],
            )
    _check_unit(item, body.unit)
    item.quantity = body.quantity
    item.unit = body.unit
    item.is_purchased = body.is_purchased
    if item.is_custom:
        if body.name is not None:
            item.name = body.name.strip()
        category = (
            food_service.category_by_slug(db, body.category_slug) if body.category_slug else None
        )
        item.category_id = category.id if category else None
        item.estimated_cost_inr = body.estimated_cost_inr
    db.commit()
    return item


def delete_item(db: Session, user: User, item_id: int) -> GroceryItem:
    """Returns the deleted item (its list id is still set)."""
    item = _own_item(db, user, item_id)
    db.delete(item)
    db.commit()
    return item


# --- Responses -----------------------------------------------------------------------------


def _item_response(item: GroceryItem, prices: PriceBook) -> GroceryItemResponse:
    food = None if item.is_custom else item.food_item
    cost = item.estimated_cost_inr
    units = list(GroceryUnit)
    if food is not None:
        buying = _buying(food)
        units = list(buying.units)
        grams = grams_for(item.quantity, item.unit, buying)
        per_100g = prices.per_100g(food)
        cost = None if grams is None or per_100g is None else round(per_100g * grams / 100, 2)
    category = item.category
    return GroceryItemResponse(
        id=item.id,
        name=item.name,
        food_id=item.food_item_id,
        category=GroceryCategory(slug=category.slug, name=category.name) if category else None,
        quantity=item.quantity,
        unit=item.unit,
        units=units,
        estimated_cost_inr=cost,
        is_purchased=item.is_purchased,
        is_custom=item.is_custom,
    )


def to_response(grocery: GroceryList, prices: PriceBook) -> GroceryListResponse:
    items = [_item_response(item, prices) for item in grocery.items]
    totals = list_totals(
        ((item.estimated_cost_inr, item.is_purchased) for item in items),
        grocery.weekly_budget_inr,
    )
    return GroceryListResponse(
        id=grocery.id,
        name=grocery.name,
        week_start=grocery.week_start,
        week_end=grocery.week_start + timedelta(days=DAYS_PER_WEEK - 1),
        days=DAYS_PER_WEEK,
        diet_plan_id=grocery.diet_plan_id,
        diet_plan_name=grocery.diet_plan.name if grocery.diet_plan else None,
        weekly_budget_inr=grocery.weekly_budget_inr,
        totals=GroceryTotals(
            estimated_total_inr=totals.estimated_total_inr,
            purchased_inr=totals.purchased_inr,
            to_buy_inr=totals.to_buy_inr,
            remaining_budget_inr=totals.remaining_budget_inr,
            unpriced_items=totals.unpriced_items,
        ),
        cost_basis=f"{COST_BASIS}; items you added use the cost you gave",
        items=items,
        created_at=grocery.created_at,
        updated_at=grocery.updated_at,
    )
