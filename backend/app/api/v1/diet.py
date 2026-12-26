"""Daily diet plans: generate, view the current plan and the history, edit, save, delete.

Every query is scoped to the signed-in user; another user's plan is reported as not found.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Query, Response, status

from app.api.deps import CurrentUserDep, DbSession, RateLimiterDep
from app.core.enums import MealType
from app.core.exceptions import RateLimitError
from app.core.rate_limit import Limit
from app.schemas.common import ErrorResponse
from app.schemas.diet import (
    DietPlanPage,
    DietPlanResponse,
    DietPlanUpdate,
    FoodAlternativesResponse,
    GeneratePlanRequest,
    MealOptionsResponse,
    ReplaceFoodRequest,
    ReplaceMealRequest,
)
from app.services import diet_change_service, diet_service
from app.services.price_service import PriceBook

router = APIRouter(prefix="/diet", tags=["diet"])

# Each generation runs the portion optimiser (about 0.2 s of CPU); 30 per 10 minutes is far
# more than a person regenerating plans needs.
GENERATIONS_PER_USER = Limit(max_events=30, window_seconds=10 * 60)

_NOT_FOUND: dict[int | str, dict[str, Any]] = {
    404: {"model": ErrorResponse, "description": "No such plan among yours"}
}

_GENERATE_DESCRIPTION = (
    "Builds a day of Indian meals from your profile: calorie and macro targets from the body "
    "analysis, your daily budget, diet type, allergies, likes and dislikes. Each meal is a "
    "template filled with foods you can eat; portions are sized together to meet the "
    "calories, then protein, within the budget, and rounded to practical steps. The new "
    "plan is a draft and replaces your previous unsaved plan. Costs are estimates."
)


@router.post(
    "/generate",
    status_code=status.HTTP_201_CREATED,
    summary="Generate a new diet plan",
    description=_GENERATE_DESCRIPTION,
    responses={
        404: {"model": ErrorResponse, "description": "Onboarding not finished yet"},
        422: {"model": ErrorResponse, "description": "No meal fits the diet and allergies"},
        429: {"model": ErrorResponse, "description": "Too many plans generated; see Retry-After"},
    },
)
def generate_plan(
    user: CurrentUserDep,
    db: DbSession,
    limiter: RateLimiterDep,
    body: GeneratePlanRequest | None = None,
) -> DietPlanResponse:
    key = f"diet-generate:{user.id}"
    wait = limiter.retry_after(key, GENERATIONS_PER_USER)
    if wait:
        raise RateLimitError(
            "You have generated many plans in a short time. Try again in a few minutes.",
            retry_after_seconds=wait,
        )
    limiter.hit(key, GENERATIONS_PER_USER)
    plan = diet_service.generate_plan(db, user, body or GeneratePlanRequest())
    return diet_service.to_response(plan, user, PriceBook.for_user(db, user))


@router.get(
    "/current",
    summary="The plan you are working on: your unsaved plan, else your current saved plan",
    responses={404: {"model": ErrorResponse, "description": "No plan yet"}},
)
def current_plan(
    user: CurrentUserDep,
    db: DbSession,
    saved: Annotated[bool, Query(description="Only the saved plan you follow")] = False,
) -> DietPlanResponse:
    plan = diet_service.current_plan(db, user, saved_only=saved)
    return diet_service.to_response(plan, user, PriceBook.for_user(db, user))


@router.get("/history", summary="Your plans, newest first")
def plan_history(
    user: CurrentUserDep,
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
    offset: Annotated[int, Query(ge=0, le=10_000)] = 0,
) -> DietPlanPage:
    plans, total = diet_service.history(db, user, limit, offset)
    prices = PriceBook.for_user(db, user)
    items = [diet_service.to_summary(plan, user, prices) for plan in plans]
    return DietPlanPage(items=items, total=total, limit=limit, offset=offset)


@router.get("/{plan_id}", summary="One of your plans", responses=_NOT_FOUND)
def read_plan(plan_id: int, user: CurrentUserDep, db: DbSession) -> DietPlanResponse:
    plan = diet_service.own_plan(db, user, plan_id)
    return diet_service.to_response(plan, user, PriceBook.for_user(db, user))


@router.put(
    "/{plan_id}",
    summary="Replace a plan: its name, foods and grams, and whether it is saved and current",
    responses={
        **_NOT_FOUND,
        409: {"model": ErrorResponse, "description": "Too many saved plans"},
    },
)
def update_plan(
    plan_id: int, body: DietPlanUpdate, user: CurrentUserDep, db: DbSession
) -> DietPlanResponse:
    plan = diet_service.update_plan(db, user, plan_id, body)
    return diet_service.to_response(plan, user, PriceBook.for_user(db, user))


@router.delete(
    "/{plan_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete one of your plans",
    responses=_NOT_FOUND,
)
def delete_plan(plan_id: int, user: CurrentUserDep, db: DbSession) -> Response:
    diet_service.delete_plan(db, user, plan_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/{plan_id}/meals/{meal_type}/options",
    summary="Other meals that could take this meal's place, to compare",
    description="Each option is sized for this meal's calories and what the rest of the day "
    "leaves of the protein, carbohydrate, fat and budget, best fit first, with its change in "
    "calories, protein and estimated cost.",
    responses=_NOT_FOUND,
)
def meal_options(
    plan_id: int, meal_type: MealType, user: CurrentUserDep, db: DbSession
) -> MealOptionsResponse:
    return diet_change_service.meal_options(db, user, plan_id, meal_type)


@router.post(
    "/{plan_id}/replace-meal",
    summary="Replace one meal with one of its options",
    responses=_NOT_FOUND,
)
def replace_meal(
    plan_id: int, body: ReplaceMealRequest, user: CurrentUserDep, db: DbSession
) -> DietPlanResponse:
    plan = diet_change_service.replace_meal(db, user, plan_id, body)
    return diet_service.to_response(plan, user, PriceBook.for_user(db, user))


@router.get(
    "/{plan_id}/items/{item_id}/alternatives",
    summary="Foods that could take this food's place, cheapest first",
    description="Substitutes keep the food's protein (protein foods and dairy), energy "
    "(staples and fats) or weight (vegetables and fruit), and show the change in calories, "
    "protein and estimated cost.",
    responses=_NOT_FOUND,
)
def food_alternatives(
    plan_id: int, item_id: int, user: CurrentUserDep, db: DbSession
) -> FoodAlternativesResponse:
    return diet_change_service.food_alternatives(db, user, plan_id, item_id)


@router.post(
    "/{plan_id}/items/{item_id}/replace",
    summary="Replace one food in a meal",
    responses=_NOT_FOUND,
)
def replace_food(
    plan_id: int, item_id: int, body: ReplaceFoodRequest, user: CurrentUserDep, db: DbSession
) -> DietPlanResponse:
    plan = diet_change_service.replace_food(db, user, plan_id, item_id, body)
    return diet_service.to_response(plan, user, PriceBook.for_user(db, user))
