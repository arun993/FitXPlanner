"""Daily diet plans: generation from meal templates, editing, saving and history.

Generation (docs/ARCHITECTURE.md §6.3):
1. Targets come from the body analysis of the saved profile; the budget, diet type,
   allergies, likes and dislikes from the profile.
2. Each meal template is filled with foods the user can eat (app/data/meals/templates.py).
3. One template is chosen per meal, then all portions are sized together by the optimiser
   (app/calculators/diet.py) and rounded to practical steps.
4. The plan stores foods and grams with a snapshot of the targets. Nutrients and costs are
   computed from the foods whenever the plan is read.
"""

from __future__ import annotations

import random
import secrets
from dataclasses import dataclass

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session, selectinload

from app.calculators.diet import (
    DayTargets,
    PortionItem,
    TemplateOption,
    choose_templates,
    meal_slots,
    optimise_portions,
)
from app.calculators.nutrition import amount_for
from app.core.enums import (
    DIET_RANK,
    Allergen,
    DietPreference,
    FoodPreferenceKind,
    MealType,
    PlanStatus,
)
from app.core.exceptions import ConflictError, DomainValidationError, NotFoundError
from app.data.foods.build import PRICE_BASIS
from app.data.meals.templates import TEMPLATES, MealTemplate, TemplateItem
from app.models import DietMeal, DietMealItem, DietPlan, FoodItem, Recipe, RecipeIngredient, User
from app.schemas.diet import (
    DietPlanResponse,
    DietPlanSummary,
    DietPlanUpdate,
    GeneratePlanRequest,
    MealResponse,
    PlanCost,
    PlanItemResponse,
    PlanNutrients,
    PlanTargets,
    PlanWarning,
)
from app.services import body_analysis_service, food_service

MAX_SAVED_PLANS = 50
PLAN_NOT_FOUND = "Diet plan not found."
COST_BASIS = f"{PRICE_BASIS}; your own prices for your own foods"

MEAL_LABELS = {
    MealType.BREAKFAST: "breakfast",
    MealType.MID_MORNING_SNACK: "mid-morning snack",
    MealType.LUNCH: "lunch",
    MealType.EVENING_SNACK: "evening snack",
    MealType.DINNER: "dinner",
}
DIET_LABELS = {
    DietPreference.VEGAN: "Vegan",
    DietPreference.VEGETARIAN: "Vegetarian",
    DietPreference.EGGETARIAN: "Eggetarian",
    DietPreference.NON_VEGETARIAN: "Non-vegetarian",
}
# Suggestions when protein falls short, by diet (foods in the catalog for that diet).
PROTEIN_FOODS = {
    DietPreference.VEGAN: "dal, soya chunks or tofu",
    DietPreference.VEGETARIAN: "dal, paneer, curd or soya chunks",
    DietPreference.EGGETARIAN: "dal, paneer, curd, soya chunks or eggs",
    DietPreference.NON_VEGETARIAN: "dal, paneer, eggs, chicken or fish",
}

# Warn when the plan misses a target by more than these shares.
KCAL_TOLERANCE = 0.05
PROTEIN_TOLERANCE = 0.05
BUDGET_TOLERANCE = 0.02
FIBRE_TOLERANCE = 0.2


def _plan_query():
    return select(DietPlan).options(
        selectinload(DietPlan.meals)
        .selectinload(DietMeal.items)
        .selectinload(DietMealItem.food_item)
        .options(
            selectinload(FoodItem.category),
            selectinload(FoodItem.allergens),
            selectinload(FoodItem.recipe)
            .selectinload(Recipe.ingredients)
            .selectinload(RecipeIngredient.food_item),
        )
    )


def own_plan(db: Session, user: User, plan_id: int) -> DietPlan:
    plan = db.scalar(_plan_query().where(DietPlan.id == plan_id, DietPlan.user_id == user.id))
    if plan is None:
        raise NotFoundError(PLAN_NOT_FOUND)
    return plan


# --- What the user can eat ---------------------------------------------------------------


@dataclass(frozen=True)
class Eater:
    diet: DietPreference
    allergies: frozenset[Allergen]
    liked: frozenset[int]
    disliked: frozenset[int]

    @classmethod
    def of(cls, user: User) -> Eater:
        profile = user.profile
        if profile is None:
            raise NotFoundError(body_analysis_service.NO_PROFILE)

        def ids(kind: FoodPreferenceKind) -> frozenset[int]:
            return frozenset(p.food_item_id for p in user.food_preferences if p.preference == kind)

        return cls(
            diet=profile.diet_preference,
            allergies=frozenset(row.allergen for row in user.allergies),
            liked=ids(FoodPreferenceKind.PREFERRED),
            disliked=ids(FoodPreferenceKind.DISLIKED),
        )

    def allergens_in(self, food: FoodItem) -> list[Allergen]:
        return sorted({row.allergen for row in food.allergens} & self.allergies)

    def fits_diet(self, food: FoodItem) -> bool:
        return DIET_RANK[food.diet_class] <= DIET_RANK[self.diet]

    def can_eat(self, food: FoodItem) -> bool:
        return (
            food.is_active
            and self.fits_diet(food)
            and not self.allergens_in(food)
            and food.id not in self.disliked
        )


@dataclass(frozen=True)
class ResolvedTemplate:
    template: MealTemplate
    items: tuple[tuple[FoodItem, TemplateItem], ...]

    @property
    def name(self) -> str:
        return self.template.name_for({food.slug or "" for food, _ in self.items})


def _template_foods(db: Session) -> dict[str, FoodItem]:
    slugs = {slug for template in TEMPLATES for line in template.items for slug in line.foods}
    foods = db.scalars(
        select(FoodItem)
        .where(FoodItem.slug.in_(slugs), FoodItem.owner_id.is_(None))
        .options(
            selectinload(FoodItem.category),
            selectinload(FoodItem.allergens),
            selectinload(FoodItem.recipe)
            .selectinload(Recipe.ingredients)
            .selectinload(RecipeIngredient.food_item),
        )
    )
    return {food.slug: food for food in foods if food.slug}


def _resolve(
    eater: Eater, foods: dict[str, FoodItem], rng: random.Random
) -> list[ResolvedTemplate]:
    """Templates filled with foods the user can eat; liked foods are preferred."""
    resolved = []
    for template in TEMPLATES:
        lines: list[tuple[FoodItem, TemplateItem]] = []
        for line in template.items:
            allowed = [foods[s] for s in line.foods if s in foods and eater.can_eat(foods[s])]
            liked = [food for food in allowed if food.id in eater.liked]
            if not allowed:
                if line.optional:
                    continue
                break
            if liked:
                pick = liked[0]
            elif line.vary:
                pick = rng.choice(allowed)
            else:
                pick = allowed[0]
            lines.append((pick, line))
        else:
            resolved.append(ResolvedTemplate(template, tuple(lines)))
    return resolved


def _per_gram(food: FoodItem) -> tuple[float, float, float, float, float, float]:
    cost = food_service.cost_per_100g(food)
    return (
        food.kcal_per_100g / 100,
        food.protein_per_100g / 100,
        food.carbs_per_100g / 100,
        food.fat_per_100g / 100,
        food.fibre_per_100g / 100,
        0.0 if cost is None else cost / 100,
    )


def _option(resolved: ResolvedTemplate, eater: Eater) -> TemplateOption:
    def total(index: int, grams: str) -> float:
        return sum(_per_gram(food)[index] * getattr(line, grams) for food, line in resolved.items)

    return TemplateOption(
        key=resolved.template.key,
        kcal=total(0, "usual_g"),
        protein_g=total(1, "usual_g"),
        cost_inr=total(5, "usual_g"),
        min_kcal=total(0, "min_g"),
        max_kcal=total(0, "max_g"),
        liked=any(food.id in eater.liked for food, _ in resolved.items),
        main_foods=frozenset(food.slug or "" for food, line in resolved.items if line.main),
    )


# --- Generation ----------------------------------------------------------------------------


def generate_plan(db: Session, user: User, body: GeneratePlanRequest) -> DietPlan:
    eater = Eater.of(user)
    profile = user.profile
    if profile is None:  # Eater.of has checked; this narrows the type
        raise NotFoundError(body_analysis_service.NO_PROFILE)
    analysis = body_analysis_service.analyse_profile(user)
    slots = meal_slots(profile.meals_per_day)
    kcal = float(analysis.calorie_target_kcal)
    macros = analysis.macros
    targets = DayTargets(
        kcal=kcal,
        protein_g=float(macros.protein_g),
        carbs_g=float(macros.carbs_g),
        fat_g=float(macros.fat_g),
        fibre_g=float(macros.fibre_g),
        budget_inr=profile.daily_budget_inr,
        meal_kcal=tuple(kcal * share for _, share in slots),
    )
    seed = body.seed if body.seed is not None else secrets.randbelow(2**31)
    resolved = _resolve(eater, _template_foods(db), random.Random(seed))

    options_by_meal: list[list[TemplateOption]] = []
    by_key = {entry.template.key: entry for entry in resolved}
    for meal_type, _ in slots:
        options = [_option(e, eater) for e in resolved if meal_type in e.template.meals]
        if not options:
            raise DomainValidationError(
                f"FitPlanner could not build a {MEAL_LABELS[meal_type]} from foods that fit "
                "your diet, allergies and dislikes. Remove a dislike or two and try again."
            )
        options_by_meal.append(options)
    chosen = choose_templates(options_by_meal, targets, seed)

    portions: list[PortionItem] = []
    foods_in_order: list[FoodItem] = []
    for meal, option in enumerate(chosen):
        for food, line in by_key[option.key].items:
            kcal_g, protein_g, carbs_g, fat_g, fibre_g, cost_g = _per_gram(food)
            portions.append(
                PortionItem(
                    meal, kcal_g, protein_g, carbs_g, fat_g, fibre_g, cost_g,
                    line.usual_g, line.min_g, line.max_g, line.step_g,
                )
            )  # fmt: skip
            foods_in_order.append(food)
    grams = optimise_portions(portions, targets)

    # Generating replaces the previous unsaved plan; saved plans stay in the history.
    for draft in db.scalars(
        select(DietPlan).where(DietPlan.user_id == user.id, DietPlan.status == PlanStatus.DRAFT)
    ):
        db.delete(draft)

    plan = DietPlan(
        user_id=user.id,
        name=f"{DIET_LABELS[eater.diet]} plan, {kcal:,.0f} kcal a day",
        status=PlanStatus.DRAFT,
        is_active=False,
        target_kcal=kcal,
        target_protein_g=targets.protein_g,
        target_carbs_g=targets.carbs_g,
        target_fat_g=targets.fat_g,
        target_fibre_g=targets.fibre_g,
        daily_budget_inr=targets.budget_inr,
        diet_preference=eater.diet,
        fitness_goal=profile.fitness_goal,
        generation_seed=seed,
    )
    index = 0
    for meal, ((meal_type, _), option) in enumerate(zip(slots, chosen, strict=True)):
        entry = by_key[option.key]
        items = []
        for position, (food, _) in enumerate(entry.items):
            weight = grams[index]
            index += 1
            if weight > 0:  # a side the plan did not need
                items.append(DietMealItem(food_item=food, quantity_g=weight, position=position))
        plan.meals.append(
            DietMeal(
                meal_type=meal_type,
                name=entry.name,
                template_key=entry.template.key,
                target_kcal=round(targets.meal_kcal[meal], 1),
                position=meal,
                items=items,
            )
        )
    db.add(plan)
    db.commit()
    return own_plan(db, user, plan.id)


# --- Reading -------------------------------------------------------------------------------


def _nutrients(food: FoodItem, grams: float) -> PlanNutrients:
    def amount(per_100g: float) -> float:
        return round(amount_for(per_100g, grams) or 0, 2)

    return PlanNutrients(
        kcal=round(amount_for(food.kcal_per_100g, grams) or 0, 1),
        protein_g=amount(food.protein_per_100g),
        carbs_g=amount(food.carbs_per_100g),
        fat_g=amount(food.fat_per_100g),
        fibre_g=amount(food.fibre_per_100g),
    )


def _add(parts: list[PlanNutrients]) -> PlanNutrients:
    return PlanNutrients(
        kcal=round(sum(p.kcal for p in parts), 1),
        protein_g=round(sum(p.protein_g for p in parts), 2),
        carbs_g=round(sum(p.carbs_g for p in parts), 2),
        fat_g=round(sum(p.fat_g for p in parts), 2),
        fibre_g=round(sum(p.fibre_g for p in parts), 2),
    )


def _item_warnings(food: FoodItem, eater: Eater | None) -> list[str]:
    warnings = []
    if not food.is_active:
        warnings.append("This food is no longer in the food list.")
    if eater is not None:
        for allergen in eater.allergens_in(food):
            warnings.append(f"Contains {allergen.value.replace('_', ' ')}, one of your allergies.")
        if not eater.fits_diet(food):
            warnings.append(f"Not part of your {DIET_LABELS[eater.diet].lower()} diet.")
        if food.id in eater.disliked:
            warnings.append("You marked this food as disliked.")
    return warnings


def _targets(plan: DietPlan) -> PlanTargets:
    return PlanTargets(
        kcal=plan.target_kcal,
        protein_g=plan.target_protein_g,
        carbs_g=plan.target_carbs_g,
        fat_g=plan.target_fat_g,
        fibre_g=plan.target_fibre_g,
        daily_budget_inr=plan.daily_budget_inr,
        diet_preference=plan.diet_preference,
        fitness_goal=plan.fitness_goal,
    )


def _targets_outdated(plan: DietPlan, user: User) -> bool:
    profile = user.profile
    if profile is None:
        return False
    analysis = body_analysis_service.analyse_profile(user)
    return (
        abs(analysis.calorie_target_kcal - plan.target_kcal) > 0.01 * plan.target_kcal
        or abs(analysis.macros.protein_g - plan.target_protein_g) > 1
        or abs(profile.daily_budget_inr - plan.daily_budget_inr) > 0.005
        or profile.diet_preference != plan.diet_preference
    )


def _plan_warnings(
    plan: DietPlan, totals: PlanNutrients, cost: float, outdated: bool
) -> list[PlanWarning]:
    warnings = []
    kcal_gap = totals.kcal - plan.target_kcal
    if abs(kcal_gap) > KCAL_TOLERANCE * plan.target_kcal:
        direction = "above" if kcal_gap > 0 else "below"
        warnings.append(
            PlanWarning(
                code="calories_off",
                severity="caution",
                message=f"The plan gives {totals.kcal:,.0f} kcal, {abs(kcal_gap):,.0f} kcal "
                f"{direction} your {plan.target_kcal:,.0f} kcal target. Adjust the portions "
                "or generate a new plan.",
            )
        )
    protein_gap = plan.target_protein_g - totals.protein_g
    if protein_gap > PROTEIN_TOLERANCE * plan.target_protein_g:
        warnings.append(
            PlanWarning(
                code="protein_short",
                severity="caution",
                message=f"Protein is {protein_gap:.0f} g below your {plan.target_protein_g:.0f} "
                f"g target. Larger portions of {PROTEIN_FOODS[plan.diet_preference]} would "
                "close the gap.",
            )
        )
    over = cost - plan.daily_budget_inr
    if over > BUDGET_TOLERANCE * plan.daily_budget_inr:
        warnings.append(
            PlanWarning(
                code="over_budget",
                severity="caution",
                message=f"The estimated cost is ₹{cost:,.0f}, ₹{over:,.0f} over your "
                f"₹{plan.daily_budget_inr:,.0f} daily budget.",
            )
        )
    fibre_gap = plan.target_fibre_g - totals.fibre_g
    if plan.target_fibre_g > 0 and fibre_gap > FIBRE_TOLERANCE * plan.target_fibre_g:
        warnings.append(
            PlanWarning(
                code="fibre_short",
                severity="info",
                message=f"Fibre is {fibre_gap:.0f} g below the {plan.target_fibre_g:.0f} g "
                "target. Whole pulses, vegetables and fruit add fibre.",
            )
        )
    if outdated:
        warnings.append(
            PlanWarning(
                code="targets_outdated",
                severity="info",
                message="Your profile has changed since this plan was made. Generate a new "
                "plan to use your current targets and budget.",
            )
        )
    return warnings


def to_response(plan: DietPlan, user: User) -> DietPlanResponse:
    eater = Eater.of(user) if user.profile is not None else None
    meals: list[MealResponse] = []
    unpriced: list[int] = []
    cost_total = 0.0
    for meal in plan.meals:
        items = []
        meal_cost = 0.0
        for row in meal.items:
            food = row.food_item
            per_100g = food_service.cost_per_100g(food)
            cost = None if per_100g is None else round(per_100g * row.quantity_g / 100, 2)
            if cost is None:
                unpriced.append(food.id)
            else:
                meal_cost += cost
            items.append(
                PlanItemResponse(
                    id=row.id,
                    food=food_service.to_summary(food, user),
                    quantity_g=row.quantity_g,
                    nutrients=_nutrients(food, row.quantity_g),
                    cost_inr=cost,
                    cost_per_100g_inr=None if per_100g is None else round(per_100g, 4),
                    warnings=_item_warnings(food, eater),
                )
            )
        cost_total += meal_cost
        meals.append(
            MealResponse(
                id=meal.id,
                meal_type=meal.meal_type,
                name=meal.name,
                template_key=meal.template_key,
                target_kcal=meal.target_kcal,
                items=items,
                totals=_add([item.nutrients for item in items]),
                cost_inr=round(meal_cost, 2),
            )
        )
    totals = _add([meal.totals for meal in meals])
    outdated = _targets_outdated(plan, user)
    return DietPlanResponse(
        id=plan.id,
        name=plan.name,
        status=plan.status,
        is_active=plan.is_active,
        created_at=plan.created_at,
        updated_at=plan.updated_at,
        generation_seed=plan.generation_seed,
        targets=_targets(plan),
        meals=meals,
        totals=totals,
        cost=PlanCost(
            total_inr=round(cost_total, 2),
            daily_budget_inr=plan.daily_budget_inr,
            basis=COST_BASIS,
            unpriced_food_ids=sorted(set(unpriced)),
        ),
        warnings=_plan_warnings(plan, totals, cost_total, outdated),
        targets_outdated=outdated,
    )


def to_summary(plan: DietPlan, user: User) -> DietPlanSummary:
    full = to_response(plan, user)
    return DietPlanSummary(
        id=plan.id,
        name=plan.name,
        status=plan.status,
        is_active=plan.is_active,
        created_at=plan.created_at,
        meal_count=len(plan.meals),
        totals=full.totals,
        cost_inr=full.cost.total_inr,
        targets=full.targets,
    )


def current_plan(db: Session, user: User, *, saved_only: bool = False) -> DietPlan:
    """The plan being worked on: the newest unsaved plan, else the plan the user follows.
    With `saved_only`, only the plan the user follows."""
    conditions: list[ColumnElement[bool]] = [DietPlan.is_active.is_(True)]
    if not saved_only:
        conditions.insert(0, DietPlan.status == PlanStatus.DRAFT)
    for condition in conditions:
        plan = db.scalar(
            _plan_query()
            .where(DietPlan.user_id == user.id, condition)
            .order_by(DietPlan.created_at.desc(), DietPlan.id.desc())
            .limit(1)
        )
        if plan is not None:
            return plan
    raise NotFoundError("You have no diet plan yet.")


def history(db: Session, user: User, limit: int, offset: int) -> tuple[list[DietPlan], int]:
    total = db.scalar(select(func.count()).select_from(DietPlan).where(DietPlan.user_id == user.id))
    plans = db.scalars(
        _plan_query()
        .where(DietPlan.user_id == user.id)
        .order_by(DietPlan.created_at.desc(), DietPlan.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(plans), total or 0


# --- Changing ------------------------------------------------------------------------------


def update_plan(db: Session, user: User, plan_id: int, body: DietPlanUpdate) -> DietPlan:
    plan = own_plan(db, user, plan_id)
    meals = {meal.meal_type: meal for meal in plan.meals}
    if {meal.meal_type for meal in body.meals} != set(meals):
        raise DomainValidationError(
            "Send every meal of the plan, and only those.",
            details=[{"field": "body.meals", "message": "Meals must match the plan's meals"}],
        )

    in_plan = {row.food_item_id: row.food_item for meal in plan.meals for row in meal.items}
    wanted = {item.food_id for meal in body.meals for item in meal.items}
    foods = food_service.visible_foods_by_id(db, user, wanted - set(in_plan))
    foods.update({food_id: in_plan[food_id] for food_id in wanted & set(in_plan)})
    details = [
        {"field": f"body.meals.{m}.items.{i}.food_id", "message": "Food not found"}
        for m, meal in enumerate(body.meals)
        for i, item in enumerate(meal.items)
        if item.food_id not in foods
    ]
    if details:
        raise DomainValidationError("Some of the chosen foods were not found.", details=details)

    if body.status == PlanStatus.SAVED and plan.status != PlanStatus.SAVED:
        saved = db.scalar(
            select(func.count())
            .select_from(DietPlan)
            .where(DietPlan.user_id == user.id, DietPlan.status == PlanStatus.SAVED)
        )
        if (saved or 0) >= MAX_SAVED_PLANS:
            raise ConflictError(
                f"You can keep up to {MAX_SAVED_PLANS} saved plans. Delete some to save more."
            )

    plan.name = body.name
    plan.status = body.status
    for meal_body in body.meals:
        meals[meal_body.meal_type].items = [
            DietMealItem(food_item=foods[item.food_id], quantity_g=item.quantity_g, position=i)
            for i, item in enumerate(meal_body.items)
        ]
    if body.is_active and not plan.is_active:
        # Clear the old current plan first: one active plan per user is a unique index.
        for other in db.scalars(
            select(DietPlan).where(DietPlan.user_id == user.id, DietPlan.is_active.is_(True))
        ):
            other.is_active = False
        db.flush()
    plan.is_active = body.is_active
    db.commit()
    db.expire_all()
    return own_plan(db, user, plan.id)


def delete_plan(db: Session, user: User, plan_id: int) -> None:
    db.delete(own_plan(db, user, plan_id))
    db.commit()
