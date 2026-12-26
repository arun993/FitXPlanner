"""Weekly grocery lists from your diet plan, with estimated costs against the weekly budget.

Costs are estimates from your prices or FitPlanner's, never market prices. Every query is
scoped to the signed-in user; another user's list or item is reported as not found.
"""

from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, Query, Response, status

from app.api.deps import CurrentUserDep, DbSession
from app.schemas.common import ErrorResponse
from app.schemas.grocery import (
    CustomItemCreate,
    GenerateGroceryRequest,
    GroceryItemUpdate,
    GroceryListResponse,
)
from app.services import grocery_service
from app.services.price_service import PriceBook

router = APIRouter(prefix="/grocery", tags=["grocery"])

_ITEM_NOT_FOUND: dict[int | str, dict[str, Any]] = {
    404: {"model": ErrorResponse, "description": "No such item among yours"}
}


def _response(db: DbSession, user: CurrentUserDep, list_id: int) -> GroceryListResponse:
    grocery = grocery_service.own_list(db, user, list_id)
    return grocery_service.to_response(grocery, PriceBook.for_user(db, user))


@router.post(
    "/generate",
    status_code=status.HTTP_201_CREATED,
    summary="Make the grocery list for a week from a diet plan",
    description=(
        "Takes the foods of the plan you follow (or the plan you name) for 7 days, turns "
        "dishes such as cooked rice and your recipes into their raw ingredients, and rounds "
        "each food up to an amount you can buy. Making the list again for the same week keeps "
        "the items you added and what you marked as bought."
    ),
    responses={404: {"model": ErrorResponse, "description": "No saved plan, or no such plan"}},
)
def generate(
    body: GenerateGroceryRequest, user: CurrentUserDep, db: DbSession
) -> GroceryListResponse:
    grocery = grocery_service.generate(db, user, body)
    return grocery_service.to_response(grocery, PriceBook.for_user(db, user))


@router.get(
    "",
    summary="Your grocery list for a week, or your latest one",
    responses={404: {"model": ErrorResponse, "description": "No list yet"}},
)
def read_list(
    user: CurrentUserDep,
    db: DbSession,
    week_start: Annotated[date | None, Query(description="The week's first day")] = None,
) -> GroceryListResponse:
    grocery = grocery_service.current_list(db, user, week_start)
    return grocery_service.to_response(grocery, PriceBook.for_user(db, user))


@router.post(
    "/items",
    status_code=status.HTTP_201_CREATED,
    summary="Add your own item to a list",
    responses={
        404: {"model": ErrorResponse, "description": "No such list among yours"},
        409: {"model": ErrorResponse, "description": "The list is full"},
    },
)
def add_item(body: CustomItemCreate, user: CurrentUserDep, db: DbSession) -> GroceryListResponse:
    item = grocery_service.add_custom(db, user, body)
    return _response(db, user, item.grocery_list_id)


@router.put(
    "/items/{item_id}",
    summary="Change an item: quantity, unit, bought or not; name, category and cost for yours",
    responses=_ITEM_NOT_FOUND,
)
def update_item(
    item_id: int, body: GroceryItemUpdate, user: CurrentUserDep, db: DbSession
) -> GroceryListResponse:
    item = grocery_service.update_item(db, user, item_id, body)
    return _response(db, user, item.grocery_list_id)


@router.delete(
    "/items/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove an item",
    responses=_ITEM_NOT_FOUND,
)
def delete_item(item_id: int, user: CurrentUserDep, db: DbSession) -> Response:
    grocery_service.delete_item(db, user, item_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
