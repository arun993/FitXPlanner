"""Progress check-ins: weight and body measurements over time, goal completion and summaries.

Every query is scoped to the signed-in user; another user's check-in is reported as not found.
"""

from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, Query, Response, status

from app.api.deps import CurrentUserDep, DbSession
from app.schemas.common import ErrorResponse, LocalDate
from app.schemas.progress import (
    ProgressHistory,
    ProgressInput,
    ProgressSummary,
    SavedProgressRecord,
)
from app.services import progress_service

router = APIRouter(prefix="/progress", tags=["progress"])

_NOT_FOUND: dict[int | str, dict[str, Any]] = {
    404: {"model": ErrorResponse, "description": "No such check-in among yours"}
}
_SAME_DAY: dict[int | str, dict[str, Any]] = {
    409: {"model": ErrorResponse, "description": "There is already a check-in on that date"}
}
_SYNC = (
    " When it is your newest check-in, its weight (and body fat, when given) also becomes "
    "your profile's, so your calorie and protein targets follow your weight."
)


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Record a check-in (one a day)",
    description="Weight is required; measurements and body fat are optional." + _SYNC,
    responses=_SAME_DAY,
)
def add_record(body: ProgressInput, user: CurrentUserDep, db: DbSession) -> SavedProgressRecord:
    record, synced = progress_service.add_record(db, user, body)
    return progress_service.to_saved(record, synced)


@router.get("/history", summary="Your check-ins, oldest first")
def read_history(
    user: CurrentUserDep,
    db: DbSession,
    start: Annotated[date | None, Query(description="From this date")] = None,
    end: Annotated[date | None, Query(description="Up to this date")] = None,
) -> ProgressHistory:
    records = progress_service.history(db, user, start, end)
    return ProgressHistory(
        items=[progress_service.to_response(record) for record in records], total=len(records)
    )


@router.get(
    "/summary",
    summary="Goal completion, and weekly and monthly summaries of weight and intake",
)
def read_summary(
    user: CurrentUserDep,
    db: DbSession,
    today: Annotated[LocalDate | None, Query(description="Your local date")] = None,
) -> ProgressSummary:
    return progress_service.summary(db, user, today)


@router.put(
    "/{record_id}",
    summary="Change a check-in",
    description="Replaces every field." + _SYNC,
    responses={**_NOT_FOUND, **_SAME_DAY},
)
def update_record(
    record_id: int, body: ProgressInput, user: CurrentUserDep, db: DbSession
) -> SavedProgressRecord:
    record, synced = progress_service.update_record(db, user, record_id, body)
    return progress_service.to_saved(record, synced)


@router.delete(
    "/{record_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a check-in",
    description="If it was your newest, your profile takes the weight of the one before it.",
    responses=_NOT_FOUND,
)
def delete_record(record_id: int, user: CurrentUserDep, db: DbSession) -> Response:
    progress_service.delete_record(db, user, record_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
