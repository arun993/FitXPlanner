"""The daily food diary: what you ate at each meal of a day, against your targets.

Every query is scoped to the signed-in user; another user's entry is reported as not found.
Dates are your local calendar dates.
"""

from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, Query, Response, status

from app.api.deps import CurrentUserDep, DbSession
from app.schemas.common import ErrorResponse
from app.schemas.diary import (
    CopyPlanRequest,
    CopyPlanResponse,
    DiaryDay,
    DiaryEntryCreate,
    DiaryEntryResponse,
    DiaryEntryUpdate,
    DiarySummary,
)
from app.services import diary_service

router = APIRouter(prefix="/diary", tags=["diary"])

_NOT_FOUND: dict[int | str, dict[str, Any]] = {
    404: {"model": ErrorResponse, "description": "No such entry among yours"}
}
_FULL: dict[int | str, dict[str, Any]] = {
    409: {"model": ErrorResponse, "description": "The day or the diary is full"}
}

DayQuery = Annotated[date, Query(description="Your local calendar date (YYYY-MM-DD)")]


@router.get("", summary="One day of your diary: meals, totals and what is left of your targets")
def read_day(
    user: CurrentUserDep,
    db: DbSession,
    day: Annotated[date, Query(alias="date", description="Your local calendar date")],
) -> DiaryDay:
    return diary_service.day_view(db, user, day)


@router.get(
    "/summary",
    summary="Daily totals for a range of days (at most 92), for charts",
    responses={422: {"model": ErrorResponse, "description": "The range is wrong or too long"}},
)
def read_summary(
    user: CurrentUserDep, db: DbSession, start: DayQuery, end: DayQuery
) -> DiarySummary:
    return diary_service.summary(db, user, start, end)


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Log a food",
    description=(
        "Saves the grams with the nutrients they give, worked out from the food's values per "
        "100 g. Later changes to a custom food do not change this entry."
    ),
    responses={**_FULL, 422: {"model": ErrorResponse, "description": "Food not found"}},
)
def add_entry(body: DiaryEntryCreate, user: CurrentUserDep, db: DbSession) -> DiaryEntryResponse:
    entry = diary_service.add_entry(db, user, body)
    return diary_service.to_entry_response(entry, user)


@router.post(
    "/copy-plan",
    status_code=status.HTTP_201_CREATED,
    summary="Log one meal, or every meal, of the saved diet plan you follow",
    responses={
        **_FULL,
        404: {"model": ErrorResponse, "description": "No saved plan"},
        422: {"model": ErrorResponse, "description": "The plan has no such meal"},
    },
)
def copy_plan(body: CopyPlanRequest, user: CurrentUserDep, db: DbSession) -> CopyPlanResponse:
    added = diary_service.copy_plan(db, user, body)
    return CopyPlanResponse(added=added, day=diary_service.day_view(db, user, body.entry_date))


@router.put(
    "/{entry_id}",
    summary="Change an entry's grams or meal",
    description="The nutrients are worked out again from the food's values per 100 g.",
    responses=_NOT_FOUND,
)
def update_entry(
    entry_id: int, body: DiaryEntryUpdate, user: CurrentUserDep, db: DbSession
) -> DiaryEntryResponse:
    entry = diary_service.update_entry(db, user, entry_id, body)
    return diary_service.to_entry_response(entry, user)


@router.delete(
    "/{entry_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove an entry",
    responses=_NOT_FOUND,
)
def delete_entry(entry_id: int, user: CurrentUserDep, db: DbSession) -> Response:
    diary_service.delete_entry(db, user, entry_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
