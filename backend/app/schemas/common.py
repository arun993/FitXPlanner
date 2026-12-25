"""Schemas shared across features."""

from datetime import UTC, date, datetime, timedelta
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, BaseModel, Field
from pydantic_core import PydanticCustomError

# Diary entries and check-ins can be backdated this far.
EARLIEST_LOCAL_DATE = date(2000, 1, 1)


def latest_local_date() -> date:
    """The latest calendar date any user can have now: time zones run up to 14 hours ahead
    of UTC, so tomorrow in UTC."""
    return datetime.now(UTC).date() + timedelta(days=1)


def _check_local_date(value: date) -> date:
    if value > latest_local_date():
        raise PydanticCustomError("date_in_future", "The date cannot be in the future")
    if value < EARLIEST_LOCAL_DATE:
        raise PydanticCustomError("date_too_early", "Use a date in 2000 or later")
    return value


LocalDate = Annotated[
    date,
    AfterValidator(_check_local_date),
    Field(description="Your local calendar date (YYYY-MM-DD), not the server's"),
]


class ErrorBody(BaseModel):
    code: str
    message: str
    details: Any = None


class ErrorResponse(BaseModel):
    """Shape of every error response (documented in OpenAPI)."""

    error: ErrorBody


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    app: str
    version: str
    environment: str
    database: Literal["ok", "unavailable"]
    ai_assistant: Literal["configured", "not_configured"]
