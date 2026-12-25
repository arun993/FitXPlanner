"""Food search and details, plus the user's own custom foods and recipes.

You see the system foods (IFCT 2017, USDA SR28 and dishes computed from them) and your own
active foods. Another user's food is reported as not found.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Query, Response, status

from app.api.deps import CurrentUserDep, DbSession
from app.calculators.budget import Metric
from app.core.enums import DietPreference, FoodKind
from app.schemas.common import ErrorResponse
from app.schemas.food import (
    CategoryResponse,
    CustomFoodInput,
    FoodDetail,
    FoodPage,
    FoodValuePage,
    RecipeInput,
)
from app.services import custom_food_service, food_service, recipe_service, value_service
from app.services.price_service import PriceBook

router = APIRouter(prefix="/foods", tags=["foods"])

_NOT_FOUND: dict[int | str, dict[str, Any]] = {
    404: {"model": ErrorResponse, "description": "No such food among yours"}
}
_CHANGE_ERRORS: dict[int | str, dict[str, Any]] = {
    **_NOT_FOUND,
    409: {"model": ErrorResponse, "description": "Name already used, or too many own foods"},
}


@router.get(
    "",
    summary="Search foods",
    description="Every word of `q` must appear in the name or a regional name (for example "
    "`dahi` or `arhar`). Exact and starting matches come first, then your own foods, then "
    "everyday foods. `diet` keeps the foods that diet allows.",
)
def search_foods(
    user: CurrentUserDep,
    db: DbSession,
    q: Annotated[str | None, Query(max_length=100)] = None,
    category: Annotated[str | None, Query(max_length=60, description="Category slug")] = None,
    diet: DietPreference | None = None,
    kind: FoodKind | None = None,
    mine: Annotated[bool, Query(description="Only your own foods and recipes")] = False,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
    offset: Annotated[int, Query(ge=0, le=10_000)] = 0,
) -> FoodPage:
    foods, total = food_service.search_foods(
        db, user, q=q, category=category, diet=diet, kind=kind, mine=mine, limit=limit,
        offset=offset,
    )  # fmt: skip
    items = [food_service.to_summary(food, user) for food in foods]
    return FoodPage(items=items, total=total, limit=limit, offset=offset)


@router.get("/categories", summary="Food categories, in display order")
def list_categories(_: CurrentUserDep, db: DbSession) -> list[CategoryResponse]:
    return [
        CategoryResponse.model_validate(category, from_attributes=True)
        for category in food_service.list_categories(db)
    ]


@router.get(
    "/value",
    summary="Foods you can eat with the most protein, or energy, for your money",
    description="Ranked with your prices where you set them. Lists foods to buy: cooked "
    "dishes are left out, and so are oils, sugar and spices from the energy ranking.",
)
def best_value(
    user: CurrentUserDep,
    db: DbSession,
    metric: Metric = Metric.PROTEIN,
    limit: Annotated[int, Query(ge=1, le=30)] = 10,
) -> FoodValuePage:
    return value_service.best_value(db, user, metric, limit)


@router.get(
    "/{food_id}",
    summary="A food with its full composition, source and estimated cost",
    responses=_NOT_FOUND,
)
def read_food(food_id: int, user: CurrentUserDep, db: DbSession) -> FoodDetail:
    food = food_service.get_visible_food(db, user, food_id)
    return food_service.to_detail(food, user, PriceBook.for_user(db, user))


@router.post(
    "/custom",
    status_code=status.HTTP_201_CREATED,
    summary="Add a food of your own (values per 100 g, e.g. from the pack label)",
    responses=_CHANGE_ERRORS,
)
def create_custom_food(body: CustomFoodInput, user: CurrentUserDep, db: DbSession) -> FoodDetail:
    food = custom_food_service.create_custom_food(db, user, body)
    return food_service.to_detail(food, user, PriceBook.for_user(db, user))


@router.put("/custom/{food_id}", summary="Replace one of your foods", responses=_CHANGE_ERRORS)
def update_custom_food(
    food_id: int, body: CustomFoodInput, user: CurrentUserDep, db: DbSession
) -> FoodDetail:
    food = custom_food_service.update_custom_food(db, user, food_id, body)
    return food_service.to_detail(food, user, PriceBook.for_user(db, user))


@router.delete(
    "/custom/{food_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete one of your foods",
    responses=_CHANGE_ERRORS,
)
def delete_custom_food(food_id: int, user: CurrentUserDep, db: DbSession) -> Response:
    custom_food_service.delete_custom_food(db, user, food_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/recipes",
    status_code=status.HTTP_201_CREATED,
    summary="Create a recipe; its nutrition is computed from the ingredients",
    responses=_CHANGE_ERRORS,
)
def create_recipe(body: RecipeInput, user: CurrentUserDep, db: DbSession) -> FoodDetail:
    food = recipe_service.create_recipe(db, user, body)
    return food_service.to_detail(food, user, PriceBook.for_user(db, user))


@router.put("/recipes/{food_id}", summary="Replace one of your recipes", responses=_CHANGE_ERRORS)
def update_recipe(
    food_id: int, body: RecipeInput, user: CurrentUserDep, db: DbSession
) -> FoodDetail:
    food = recipe_service.update_recipe(db, user, food_id, body)
    return food_service.to_detail(food, user, PriceBook.for_user(db, user))


@router.delete(
    "/recipes/{food_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete one of your recipes",
    responses=_CHANGE_ERRORS,
)
def delete_recipe(food_id: int, user: CurrentUserDep, db: DbSession) -> Response:
    recipe_service.delete_recipe(db, user, food_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
