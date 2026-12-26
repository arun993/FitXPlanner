"""Replacing a meal or a single food in a diet plan, with options to compare first.

Meal options: other templates for the same meal, each sized by the portion optimiser for
what the rest of the day leaves (calories of this meal, the protein, carbohydrate, fat and
budget still needed), best fit first. Applying one replaces only that meal.

Food alternatives: foods that can stand in for the chosen one (its swap group, else foods of
the same role), with the grams that keep its protein, energy or weight, cheapest first.

Both are deterministic for a plan, so the option the user picks is the one applied.
"""

from __future__ import annotations

import random

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.calculators.budget import MATCH_BY_ROLE, MatchBy, matched_grams, swap_options
from app.calculators.diet import DayTargets, objective, optimise_portions
from app.core.enums import MealRole, MealType
from app.core.exceptions import DomainValidationError, NotFoundError
from app.data.meals.templates import SWAP_GROUPS
from app.models import DietMeal, DietMealItem, DietPlan, FoodItem, Recipe, RecipeIngredient, User
from app.schemas.diet import (
    FoodAlternative,
    FoodAlternativesResponse,
    MealOption,
    MealOptionsResponse,
    OptionItem,
    PlanChange,
    PlanNutrients,
    ReplaceFoodRequest,
    ReplaceMealRequest,
)
from app.services import food_service
from app.services.diet_names import renamed_meal, short_food_name
from app.services.diet_service import (
    MAIN_GROUPS,
    Eater,
    ResolvedTemplate,
    add_nutrients,
    food_value,
    nutrients_for_grams,
    own_plan,
    portion_item,
    resolve_templates,
    template_foods,
    touch,
)
from app.services.price_service import PriceBook

MEAL_OPTIONS = 4
FOOD_ALTERNATIVES = 8


def _meal(plan: DietPlan, meal_type: MealType) -> DietMeal:
    for meal in plan.meals:
        if meal.meal_type == meal_type:
            return meal
    raise NotFoundError("This plan has no such meal.")


def _item(plan: DietPlan, item_id: int) -> tuple[DietMeal, DietMealItem]:
    for meal in plan.meals:
        for row in meal.items:
            if row.id == item_id:
                return meal, row
    raise NotFoundError("Food not found in this plan.")


def _cost(food: FoodItem, grams: float, prices: PriceBook) -> float | None:
    per_100g = prices.per_100g(food)
    return None if per_100g is None else round(per_100g * grams / 100, 2)


def _option_item(food: FoodItem, grams: float, user: User, prices: PriceBook) -> OptionItem:
    return OptionItem(
        food=food_service.to_summary(food, user),
        quantity_g=grams,
        nutrients=nutrients_for_grams(food, grams),
        cost_inr=_cost(food, grams, prices),
    )


def _change(
    new: PlanNutrients, new_cost: float | None, old: PlanNutrients, old_cost: float | None
) -> PlanChange:
    cost = None if new_cost is None or old_cost is None else round(new_cost - old_cost, 2)
    return PlanChange(
        kcal=round(new.kcal - old.kcal, 1),
        protein_g=round(new.protein_g - old.protein_g, 2),
        cost_inr=cost,
    )


# --- Meals ---------------------------------------------------------------------------------


def _meal_items(meal: DietMeal, user: User, prices: PriceBook) -> list[OptionItem]:
    return [_option_item(row.food_item, row.quantity_g, user, prices) for row in meal.items]


def _meal_targets(plan: DietPlan, meal: DietMeal, user: User, prices: PriceBook) -> DayTargets:
    """This meal's calories, and what the rest of the day leaves of the other targets."""
    others = [
        item
        for other in plan.meals
        if other.id != meal.id
        for item in _meal_items(other, user, prices)
    ]
    rest = add_nutrients([item.nutrients for item in others])
    rest_cost = sum(item.cost_inr or 0 for item in others)

    # At least the meal's own share of each target, so a day already rich in protein
    # does not shrink the new meal below its calories to avoid "extra" protein.
    share = meal.target_kcal / plan.target_kcal

    def left(target: float, used: float) -> float:
        return max(target - used, share * target)

    return DayTargets(
        kcal=meal.target_kcal,
        protein_g=left(plan.target_protein_g, rest.protein_g),
        carbs_g=left(plan.target_carbs_g, rest.carbs_g),
        fat_g=left(plan.target_fat_g, rest.fat_g),
        fibre_g=max(plan.target_fibre_g - rest.fibre_g, 0),
        budget_inr=left(plan.daily_budget_inr, rest_cost),
        meal_kcal=(meal.target_kcal,),
    )


def _sized(
    entry: ResolvedTemplate, targets: DayTargets, prices: PriceBook
) -> tuple[list[tuple[FoodItem, float]], float]:
    """The template's foods with grams for this meal, and how well they fit (lower is better)."""
    portions = [
        portion_item(0, food, prices, (line.usual_g, line.min_g, line.max_g, line.step_g))
        for food, line in entry.items
    ]
    grams = optimise_portions(portions, targets)
    fit = objective(portions, grams, targets)
    foods = [(food, g) for (food, _), g in zip(entry.items, grams, strict=True) if g > 0]
    return foods, fit


def _candidates(db: Session, user: User, plan: DietPlan, meal: DietMeal) -> list[ResolvedTemplate]:
    eater = Eater.of(user)
    # The same plan and meal always fill templates the same way.
    rng = random.Random(f"{plan.generation_seed or plan.id}:{meal.meal_type.value}")
    return [
        entry
        for entry in resolve_templates(eater, template_foods(db), rng)
        if meal.meal_type in entry.template.meals and entry.template.key != meal.template_key
    ]


def _as_option(
    key: str | None, name: str, items: list[OptionItem], base: MealOption | None
) -> MealOption:
    totals = add_nutrients([item.nutrients for item in items])
    cost = round(sum(item.cost_inr or 0 for item in items), 2)
    change = (
        PlanChange(kcal=0, protein_g=0, cost_inr=0)
        if base is None
        else _change(totals, cost, base.totals, base.cost_inr)
    )
    return MealOption(
        template_key=key, name=name, items=items, totals=totals, cost_inr=cost, change=change
    )


def meal_options(db: Session, user: User, plan_id: int, meal_type: MealType) -> MealOptionsResponse:
    plan = own_plan(db, user, plan_id)
    meal = _meal(plan, meal_type)
    prices = PriceBook.for_user(db, user)
    current = _as_option(meal.template_key, meal.name, _meal_items(meal, user, prices), None)
    targets = _meal_targets(plan, meal, user, prices)
    sized = []
    for entry in _candidates(db, user, plan, meal):
        foods, fit = _sized(entry, targets, prices)
        sized.append((fit, entry.template.key, entry, foods))
    sized.sort(key=lambda row: (row[0], row[1]))
    options = [
        _as_option(
            entry.template.key,
            entry.name,
            [_option_item(food, grams, user, prices) for food, grams in foods],
            current,
        )
        for _, _, entry, foods in sized[:MEAL_OPTIONS]
    ]
    return MealOptionsResponse(
        meal_type=meal_type, target_kcal=meal.target_kcal, current=current, options=options
    )


def replace_meal(db: Session, user: User, plan_id: int, body: ReplaceMealRequest) -> DietPlan:
    plan = own_plan(db, user, plan_id)
    meal = _meal(plan, body.meal_type)
    entry = next(
        (e for e in _candidates(db, user, plan, meal) if e.template.key == body.template_key),
        None,
    )
    if entry is None:
        message = "Choose one of the meal options for this meal"
        raise DomainValidationError(
            message, details=[{"field": "body.template_key", "message": message}]
        )
    prices = PriceBook.for_user(db, user)
    foods, _ = _sized(entry, _meal_targets(plan, meal, user, prices), prices)
    meal.items = [
        DietMealItem(food_item=food, quantity_g=grams, position=position)
        for position, (food, grams) in enumerate(foods)
    ]
    meal.name = entry.name
    meal.template_key = entry.template.key
    touch(plan)
    db.commit()
    db.expire_all()
    return own_plan(db, user, plan.id)


# --- Single foods --------------------------------------------------------------------------


def _group_of(food: FoodItem) -> str | None:
    return next((name for name, slugs in SWAP_GROUPS.items() if food.slug in slugs), None)


def _role_foods(db: Session, user: User, role: MealRole) -> list[FoodItem]:
    """Everyday system foods and the user's own foods with this meal role."""
    return list(
        db.scalars(
            select(FoodItem)
            .where(
                FoodItem.is_active.is_(True),
                FoodItem.meal_role == role,
                (FoodItem.owner_id.is_(None) & FoodItem.is_common.is_(True))
                | (FoodItem.owner_id == user.id),
            )
            .options(
                selectinload(FoodItem.category),
                selectinload(FoodItem.allergens),
                selectinload(FoodItem.recipe)
                .selectinload(Recipe.ingredients)
                .selectinload(RecipeIngredient.food_item),
            )
            .order_by(FoodItem.id)
        )
    )


def _substitutes(db: Session, user: User, meal: DietMeal, food: FoodItem) -> list[FoodItem]:
    eater = Eater.of(user)
    group = _group_of(food)
    if group is not None:
        catalog = template_foods(db)
        pool = [catalog[slug] for slug in SWAP_GROUPS[group] if slug in catalog]
    else:
        pool = _role_foods(db, user, food.meal_role)
    in_meal = {row.food_item_id for row in meal.items}
    return [f for f in pool if f.id not in in_meal and eater.can_eat(f)]


def _match_by(food: FoodItem) -> MatchBy:
    return MATCH_BY_ROLE[food.meal_role]


def food_alternatives(
    db: Session, user: User, plan_id: int, item_id: int
) -> FoodAlternativesResponse:
    plan = own_plan(db, user, plan_id)
    meal, row = _item(plan, item_id)
    prices = PriceBook.for_user(db, user)
    food = row.food_item
    by = _match_by(food)
    base = _option_item(food, row.quantity_g, user, prices)
    current = FoodAlternative(
        **base.model_dump(), change=PlanChange(kcal=0, protein_g=0, cost_inr=0)
    )
    candidates = {f.id: f for f in _substitutes(db, user, meal, food)}
    swaps = swap_options(
        food_value(food, prices),
        row.quantity_g,
        [food_value(f, prices) for f in candidates.values()],
        by,
    )
    alternatives = []
    for option in swaps[:FOOD_ALTERNATIVES]:
        item = _option_item(candidates[option.food.key], option.grams, user, prices)
        alternatives.append(
            FoodAlternative(
                **item.model_dump(),
                change=_change(item.nutrients, item.cost_inr, base.nutrients, base.cost_inr),
            )
        )
    return FoodAlternativesResponse(
        item_id=row.id, match_by=by.value, current=current, alternatives=alternatives
    )


def replace_food(
    db: Session, user: User, plan_id: int, item_id: int, body: ReplaceFoodRequest
) -> DietPlan:
    plan = own_plan(db, user, plan_id)
    meal, row = _item(plan, item_id)
    new = food_service.visible_foods_by_id(db, user, {body.food_id}).get(body.food_id)

    def reject(message: str) -> DomainValidationError:
        return DomainValidationError(
            message, details=[{"field": "body.food_id", "message": message}]
        )

    if new is None:
        raise reject("Food not found")
    if new.id != row.food_item_id and any(other.food_item_id == new.id for other in meal.items):
        raise reject("This food is already in the meal; change its grams instead")
    old = row.food_item
    prices = PriceBook.for_user(db, user)
    grams = body.quantity_g
    if grams is None:
        grams = matched_grams(
            food_value(old, prices), row.quantity_g, food_value(new, prices), _match_by(old)
        )
    row.food_item = new
    row.quantity_g = min(max(grams or row.quantity_g, 1.0), 2000.0)
    meal.name = renamed_meal(
        meal.name,
        short_food_name(old.name, old.serving_unit),
        short_food_name(new.name, new.serving_unit),
        mention=_group_of(old) in MAIN_GROUPS or old.meal_role is MealRole.PROTEIN,
    )
    touch(plan)
    db.commit()
    db.expire_all()
    return own_plan(db, user, plan.id)
