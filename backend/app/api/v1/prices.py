"""Your own prices for system foods. They replace FitPlanner's estimates in every cost:
the calculator, recipes, diet plans and the value rankings. Still estimates, never market
data."""

from fastapi import APIRouter, Response, status

from app.api.deps import CurrentUserDep, DbSession
from app.calculators.nutrition import cost_for
from app.models import User, UserFoodPrice
from app.schemas.common import ErrorResponse
from app.schemas.food import DefaultPrice, PriceInput, UserPriceResponse
from app.services import food_service, price_service

router = APIRouter(prefix="/prices", tags=["prices"])


def _response(row: UserFoodPrice, user: User) -> UserPriceResponse:
    food = row.food_item
    default = None
    if food.price_inr is not None and food.price_quantity_g is not None:
        default = DefaultPrice(
            price_inr=food.price_inr,
            price_quantity_g=food.price_quantity_g,
            price_unit_label=food.price_unit_label,
            per_100g_inr=round(cost_for(100, food.price_inr, food.price_quantity_g) or 0, 2),
        )
    return UserPriceResponse(
        food=food_service.to_summary(food, user),
        price_inr=row.price_inr,
        price_quantity_g=row.price_quantity_g,
        per_100g_inr=round(cost_for(100, row.price_inr, row.price_quantity_g) or 0, 2),
        default=default,
        updated_at=row.updated_at,
    )


@router.get("", summary="Your prices, most recently changed first")
def list_prices(user: CurrentUserDep, db: DbSession) -> list[UserPriceResponse]:
    return [_response(row, user) for row in price_service.list_prices(db, user)]


@router.put(
    "/{food_id}",
    summary="Set your price for a food (replaces FitPlanner's estimate for you)",
    responses={
        404: {"model": ErrorResponse, "description": "Not a system food"},
        422: {"model": ErrorResponse, "description": "A dish, priced by its ingredients"},
    },
)
def set_price(
    food_id: int, body: PriceInput, user: CurrentUserDep, db: DbSession
) -> UserPriceResponse:
    row = price_service.set_price(db, user, food_id, body.price_inr, body.price_quantity_g)
    return _response(row, user)


@router.delete(
    "/{food_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Go back to FitPlanner's estimate",
    responses={404: {"model": ErrorResponse, "description": "You set no price for it"}},
)
def delete_price(food_id: int, user: CurrentUserDep, db: DbSession) -> Response:
    price_service.delete_price(db, user, food_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
