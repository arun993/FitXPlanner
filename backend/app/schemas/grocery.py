"""Request and response bodies for /grocery (weekly grocery lists)."""

from datetime import UTC, date, datetime, timedelta
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, field_validator
from pydantic_core import PydanticCustomError

from app.core.enums import GroceryUnit
from app.schemas.common import EARLIEST_LOCAL_DATE

# A list can be made for this many days ahead (next week, the week after).
MAX_DAYS_AHEAD = 35


def _check_week_start(value: date) -> date:
    if value > datetime.now(UTC).date() + timedelta(days=MAX_DAYS_AHEAD):
        raise PydanticCustomError("date_too_late", "Use a week within the next 5 weeks")
    if value < EARLIEST_LOCAL_DATE:
        raise PydanticCustomError("date_too_early", "Use a date in 2000 or later")
    return value


WeekStart = Annotated[
    date,
    AfterValidator(_check_week_start),
    Field(description="The first day of the week, in your local calendar (usually a Monday)"),
]


class GenerateGroceryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    week_start: WeekStart
    diet_plan_id: int | None = Field(
        default=None, ge=1, description="One of your plans; leave it out for the plan you follow"
    )


class _ItemFields(BaseModel):
    quantity: float = Field(gt=0, le=100_000)
    unit: GroceryUnit

    @field_validator("quantity")
    @classmethod
    def _stored_precision(cls, value: float) -> float:
        return round(value, 2)


class CustomItemCreate(_ItemFields):
    model_config = ConfigDict(extra="forbid")

    list_id: int = Field(ge=1)
    name: str = Field(min_length=1, max_length=150)
    category_slug: str | None = Field(default=None, max_length=50)
    estimated_cost_inr: float | None = Field(default=None, ge=0, le=1_000_000)

    @field_validator("name")
    @classmethod
    def _strip(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Enter a name")
        return value.strip()


class GroceryItemUpdate(_ItemFields):
    """The whole item. Name, category and cost can change only on items you added."""

    model_config = ConfigDict(extra="forbid")

    is_purchased: bool
    name: str | None = Field(default=None, min_length=1, max_length=150)
    category_slug: str | None = Field(default=None, max_length=50)
    estimated_cost_inr: float | None = Field(default=None, ge=0, le=1_000_000)


class GroceryCategory(BaseModel):
    slug: str
    name: str


class GroceryItemResponse(BaseModel):
    id: int
    name: str
    food_id: int | None = Field(description="None for items you typed in")
    category: GroceryCategory | None
    quantity: float
    unit: GroceryUnit
    units: list[GroceryUnit] = Field(description="Units this item's quantity can be given in")
    estimated_cost_inr: float | None = Field(
        description="From your prices or FitPlanner's estimates; yours for items you added"
    )
    is_purchased: bool
    is_custom: bool


class GroceryTotals(BaseModel):
    is_estimate: Literal[True] = True
    estimated_total_inr: float
    purchased_inr: float
    to_buy_inr: float
    remaining_budget_inr: float = Field(description="Negative when over the budget")
    unpriced_items: int


class GroceryListResponse(BaseModel):
    id: int
    name: str
    week_start: date
    week_end: date
    days: int
    diet_plan_id: int | None = Field(description="None once the plan is deleted")
    diet_plan_name: str | None
    weekly_budget_inr: float = Field(description="Your daily budget × 7 when the list was made")
    totals: GroceryTotals
    cost_basis: str
    items: list[GroceryItemResponse] = Field(description="By category, then name")
    created_at: datetime
    updated_at: datetime


class GroceryListSummary(BaseModel):
    id: int
    name: str
    week_start: date
    item_count: int
