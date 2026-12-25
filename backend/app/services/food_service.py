"""Food search, food details, cost estimates and the user's own custom foods.

A user sees the system foods plus their own active custom foods and recipes. Anything else,
including another user's food, is reported as not found.
"""

from __future__ import annotations

from sqlalchemy import ColumnElement, and_, case, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.calculators.nutrition import cost_for
from app.core.enums import DIET_RANK, DietPreference, FoodKind
from app.core.exceptions import ConflictError, DomainValidationError, NotFoundError
from app.data.foods.build import PRICE_BASIS
from app.models import FoodCategory, FoodItem, RecipeIngredient, User
from app.schemas.food import (
    CategoryRef,
    CostEstimate,
    FoodDetail,
    FoodSummary,
    NutrientsPer100g,
    RecipeIngredientResponse,
    RecipeResponse,
)

# Custom foods and recipes one account can keep (active ones), so a script cannot fill the
# database through a free guest account.
MAX_OWN_FOODS = 200
OWN_PRICE_BASIS = "Your estimate"
INGREDIENT_PRICE_BASIS = "Sum of the ingredients' estimated prices"
MAX_SEARCH_TERMS = 6
FOOD_NOT_FOUND = "Food not found."


def visible_to(user: User) -> ColumnElement[bool]:
    return and_(
        FoodItem.is_active.is_(True),
        or_(FoodItem.owner_id.is_(None), FoodItem.owner_id == user.id),
    )


def list_categories(db: Session) -> list[FoodCategory]:
    return list(db.scalars(select(FoodCategory).order_by(FoodCategory.sort_order)))


def _like_pattern(term: str) -> str:
    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def search_foods(
    db: Session,
    user: User,
    *,
    q: str | None = None,
    category: str | None = None,
    diet: DietPreference | None = None,
    kind: FoodKind | None = None,
    mine: bool = False,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[FoodItem], int]:
    """Foods matching every word of `q` in their name or search aliases (Hindi and regional
    names), ordered: exact name, name starting with the query, your own foods, everyday
    foods, then alphabetically."""
    conditions = [visible_to(user)]
    if mine:
        conditions.append(FoodItem.owner_id == user.id)
    if category:
        conditions.append(FoodItem.category.has(FoodCategory.slug == category))
    if kind:
        conditions.append(FoodItem.kind == kind)
    if diet:
        allowed = [d for d, rank in DIET_RANK.items() if rank <= DIET_RANK[diet]]
        conditions.append(FoodItem.diet_class.in_(allowed))

    query_text = " ".join((q or "").lower().split())
    for term in query_text.split()[:MAX_SEARCH_TERMS]:
        pattern = _like_pattern(term)
        conditions.append(
            or_(
                FoodItem.name.ilike(pattern, escape="\\"),
                FoodItem.search_aliases.ilike(pattern, escape="\\"),
            )
        )

    total = db.scalar(select(func.count()).select_from(FoodItem).where(*conditions)) or 0

    ordering = []
    if query_text:
        name = func.lower(FoodItem.name)
        prefix = _like_pattern(query_text)[1:]  # "rice%" rather than "%rice%"
        ordering.append(
            case(
                (name == query_text, 0),
                (name.like(prefix, escape="\\"), 1),
                else_=2,
            )
        )
    ordering += [
        case((FoodItem.owner_id.is_(None), 1), else_=0),
        FoodItem.is_common.desc(),
        FoodItem.name,
        FoodItem.id,
    ]
    foods = db.scalars(
        select(FoodItem)
        .where(*conditions)
        .options(selectinload(FoodItem.category), selectinload(FoodItem.allergens))
        .order_by(*ordering)
        .limit(limit)
        .offset(offset)
    )
    return list(foods), total


def get_visible_food(db: Session, user: User, food_id: int) -> FoodItem:
    food = db.scalar(
        select(FoodItem)
        .where(FoodItem.id == food_id, visible_to(user))
        .options(
            selectinload(FoodItem.category),
            selectinload(FoodItem.allergens),
            selectinload(FoodItem.recipe),
        )
    )
    if food is None:
        raise NotFoundError(FOOD_NOT_FOUND)
    return food


def visible_foods_by_id(db: Session, user: User, food_ids: set[int]) -> dict[int, FoodItem]:
    if not food_ids:
        return {}
    foods = db.scalars(
        select(FoodItem)
        .where(FoodItem.id.in_(food_ids), visible_to(user))
        .options(
            selectinload(FoodItem.category),
            selectinload(FoodItem.allergens),
            selectinload(FoodItem.recipe),
        )
    )
    return {food.id: food for food in foods}


# --- Cost --------------------------------------------------------------------------------

_MAX_RECIPE_DEPTH = 10


def cost_per_100g(food: FoodItem, _depth: int = 0) -> float | None:
    """Estimated cost of 100 g: from the food's own price, or for a dish the sum of its
    ingredients' costs spread over the cooked weight. None when any price is missing."""
    if food.price_inr is not None and food.price_quantity_g is not None:
        return cost_for(100, food.price_inr, food.price_quantity_g)
    recipe = food.recipe
    if recipe is None or _depth >= _MAX_RECIPE_DEPTH:
        return None
    total = 0.0
    for ingredient in recipe.ingredients:
        per_100g = cost_per_100g(ingredient.food_item, _depth + 1)
        if per_100g is None:
            return None
        total += per_100g * ingredient.quantity_g / 100
    return total * 100 / recipe.total_yield_g


def cost_basis(food: FoodItem) -> str:
    if food.price_inr is None:
        return INGREDIENT_PRICE_BASIS
    return PRICE_BASIS if food.owner_id is None else OWN_PRICE_BASIS


def cost_estimate(food: FoodItem) -> CostEstimate | None:
    per_100g = cost_per_100g(food)
    if per_100g is None:
        return None
    return CostEstimate(
        basis=cost_basis(food),
        per_100g_inr=round(per_100g, 2),
        per_serving_inr=round(per_100g * food.serving_size_g / 100, 2),
        price_inr=food.price_inr,
        price_quantity_g=food.price_quantity_g,
        price_unit_label=food.price_unit_label,
    )


# --- Responses ---------------------------------------------------------------------------


def nutrients_per_100g(food: FoodItem) -> NutrientsPer100g:
    return NutrientsPer100g(
        kcal=food.kcal_per_100g,
        protein_g=food.protein_per_100g,
        carbs_g=food.carbs_per_100g,
        fat_g=food.fat_per_100g,
        fibre_g=food.fibre_per_100g,
        sugar_g=food.sugar_per_100g,
        sodium_mg=food.sodium_mg_per_100g,
        calcium_mg=food.calcium_mg_per_100g,
        iron_mg=food.iron_mg_per_100g,
    )


def _summary_fields(food: FoodItem, user: User) -> dict:
    return {
        "id": food.id,
        "name": food.name,
        "category": CategoryRef(
            id=food.category.id, slug=food.category.slug, name=food.category.name
        ),
        "kind": food.kind,
        "diet_class": food.diet_class,
        "preparation": food.preparation,
        "meal_role": food.meal_role,
        "serving_unit": food.serving_unit,
        "serving_size_g": food.serving_size_g,
        "per_100g": nutrients_per_100g(food),
        "allergens": sorted(row.allergen for row in food.allergens),
        "source": food.source,
        "is_common": food.is_common,
        "is_own": food.owner_id == user.id,
    }


def to_summary(food: FoodItem, user: User) -> FoodSummary:
    return FoodSummary(**_summary_fields(food, user))


def to_detail(food: FoodItem, user: User) -> FoodDetail:
    recipe = None
    if food.recipe is not None:
        recipe = RecipeResponse(
            total_yield_g=food.recipe.total_yield_g,
            servings=food.recipe.servings,
            instructions=food.recipe.instructions,
            ingredients=[
                RecipeIngredientResponse(
                    food_id=row.food_item_id, name=row.food_item.name, quantity_g=row.quantity_g
                )
                for row in food.recipe.ingredients
            ],
        )
    aliases = [alias.strip() for alias in (food.search_aliases or "").split(",")]
    return FoodDetail(
        **_summary_fields(food, user),
        aliases=[alias for alias in aliases if alias],
        source_ref=food.source_ref,
        notes=food.notes,
        cost=cost_estimate(food),
        recipe=recipe,
    )


# --- Your own foods ----------------------------------------------------------------------


def category_by_slug(db: Session, slug: str) -> FoodCategory:
    category = db.scalar(select(FoodCategory).where(FoodCategory.slug == slug))
    if category is None:
        raise DomainValidationError(
            "Unknown food category.",
            details=[{"field": "body.category_slug", "message": "Choose one of the categories"}],
        )
    return category


def check_room_and_name(
    db: Session, user: User, name: str, *, current: FoodItem | None = None
) -> None:
    """At most MAX_OWN_FOODS active foods per user, and no two with the same name."""
    own = [FoodItem.owner_id == user.id, FoodItem.is_active.is_(True)]
    if current is None:
        count = db.scalar(select(func.count()).select_from(FoodItem).where(*own)) or 0
        if count >= MAX_OWN_FOODS:
            raise ConflictError(
                f"You can keep up to {MAX_OWN_FOODS} foods and recipes of your own. "
                "Delete some to add more."
            )
    same_name = select(FoodItem.id).where(*own, func.lower(FoodItem.name) == name.lower())
    if current is not None:
        same_name = same_name.where(FoodItem.id != current.id)
    if db.scalar(same_name.limit(1)) is not None:
        message = "You already have a food or recipe with this name."
        raise ConflictError(message, details=[{"field": "body.name", "message": message}])


def own_food(db: Session, user: User, food_id: int, kind: FoodKind) -> FoodItem:
    """One of the user's own active foods of the given kind, or 404."""
    food = db.scalar(
        select(FoodItem)
        .where(
            FoodItem.id == food_id,
            FoodItem.owner_id == user.id,
            FoodItem.kind == kind,
            FoodItem.is_active.is_(True),
        )
        .options(
            selectinload(FoodItem.category),
            selectinload(FoodItem.allergens),
            selectinload(FoodItem.recipe),
        )
    )
    if food is None:
        raise NotFoundError(FOOD_NOT_FOUND)
    return food


def ensure_not_an_ingredient(db: Session, user: User, food: FoodItem) -> None:
    used_in = db.scalars(
        select(FoodItem.name)
        .join(FoodItem.recipe)
        .join(RecipeIngredient)
        .where(
            RecipeIngredient.food_item_id == food.id,
            FoodItem.owner_id == user.id,
            FoodItem.is_active.is_(True),
        )
        .order_by(FoodItem.name)
    ).all()
    if used_in:
        raise ConflictError(
            f"{food.name} is an ingredient of {', '.join(used_in)}. "
            "Remove it from those recipes first."
        )


def deactivate_own_food(db: Session, user: User, food: FoodItem) -> None:
    """Soft delete: history (diary entries, plans) keeps referring to the row, and the name
    becomes free again. The user's like or dislike of it is removed."""
    ensure_not_an_ingredient(db, user, food)
    food.is_active = False
    user.food_preferences = [row for row in user.food_preferences if row.food_item_id != food.id]
    db.commit()
