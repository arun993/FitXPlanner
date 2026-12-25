"""Weight and measurement check-ins, goal completion, and weekly and monthly summaries.

One check-in per day. The newest check-in is the user's current weight: saving it also
updates the profile's weight (and body fat, when given), so the targets follow (D77).
Goal completion runs from the first check-in to the profile's target weight (D79).
"""

from __future__ import annotations

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.calculators.progress import (
    DayIntake,
    PeriodKind,
    goal_progress,
    recent_periods,
    summarise_periods,
)
from app.core.exceptions import ConflictError, NotFoundError
from app.models import ProgressRecord, User
from app.schemas.common import latest_local_date
from app.schemas.progress import (
    GoalProgressResponse,
    PeriodSummaryResponse,
    ProgressInput,
    ProgressRecordResponse,
    ProgressSummary,
    SavedProgressRecord,
)
from app.services import diary_service

# More than ten years of daily check-ins.
MAX_RECORDS = 5_000
RECORD_NOT_FOUND = "Check-in not found."
SAME_DAY = "You already have a check-in on this date. Change that one instead."
WEEKS_SHOWN = 8
MONTHS_SHOWN = 6
_FIELDS = ("weight_kg", "waist_cm", "chest_cm", "arm_cm", "hip_cm", "body_fat_pct", "notes")


def own_record(db: Session, user: User, record_id: int) -> ProgressRecord:
    record = db.scalar(
        select(ProgressRecord).where(
            ProgressRecord.id == record_id, ProgressRecord.user_id == user.id
        )
    )
    if record is None:
        raise NotFoundError(RECORD_NOT_FOUND)
    return record


def _newest(db: Session, user: User) -> ProgressRecord | None:
    return db.scalar(
        select(ProgressRecord)
        .where(ProgressRecord.user_id == user.id)
        .order_by(ProgressRecord.recorded_on.desc())
        .limit(1)
    )


def _taken(db: Session, user: User, day: date, other_than: int | None = None) -> bool:
    query = select(ProgressRecord.id).where(
        ProgressRecord.user_id == user.id, ProgressRecord.recorded_on == day
    )
    if other_than is not None:
        query = query.where(ProgressRecord.id != other_than)
    return db.scalar(query) is not None


def _sync_profile(user: User, newest: ProgressRecord | None) -> bool:
    """Copy the newest check-in's weight and body fat into the profile. True if it changed."""
    profile = user.profile
    if profile is None or newest is None:
        return False
    changed = False
    if abs(profile.current_weight_kg - newest.weight_kg) > 0.001:
        profile.current_weight_kg = newest.weight_kg
        changed = True
    if newest.body_fat_pct is not None and profile.body_fat_pct != newest.body_fat_pct:
        profile.body_fat_pct = newest.body_fat_pct
        changed = True
    return changed


def _flush(db: Session) -> None:
    try:
        db.flush()
    except IntegrityError as exc:  # two requests for the same day at once
        db.rollback()
        raise ConflictError(SAME_DAY) from exc


def _after_change(db: Session, user: User, touched: int, newest_before: int | None) -> bool:
    """Sync the profile when the change involved the newest check-in, before or after."""
    _flush(db)
    newest = _newest(db, user)
    if touched not in (newest_before, newest.id if newest else None):
        return False
    return _sync_profile(user, newest)


def add_record(db: Session, user: User, body: ProgressInput) -> tuple[ProgressRecord, bool]:
    if _taken(db, user, body.recorded_on):
        raise ConflictError(SAME_DAY)
    count = db.scalar(
        select(func.count()).select_from(ProgressRecord).where(ProgressRecord.user_id == user.id)
    )
    if (count or 0) >= MAX_RECORDS:
        raise ConflictError(f"You can keep up to {MAX_RECORDS:,} check-ins.")
    newest = _newest(db, user)
    record = ProgressRecord(user_id=user.id, recorded_on=body.recorded_on)
    for field in _FIELDS:
        setattr(record, field, getattr(body, field))
    db.add(record)
    _flush(db)
    synced = _after_change(db, user, record.id, newest.id if newest else None)
    db.commit()
    return record, synced


def update_record(
    db: Session, user: User, record_id: int, body: ProgressInput
) -> tuple[ProgressRecord, bool]:
    record = own_record(db, user, record_id)
    if _taken(db, user, body.recorded_on, other_than=record.id):
        raise ConflictError(SAME_DAY)
    newest = _newest(db, user)
    record.recorded_on = body.recorded_on
    for field in _FIELDS:
        setattr(record, field, getattr(body, field))
    synced = _after_change(db, user, record.id, newest.id if newest else None)
    db.commit()
    db.refresh(record)
    return record, synced


def delete_record(db: Session, user: User, record_id: int) -> None:
    record = own_record(db, user, record_id)
    newest = _newest(db, user)
    db.delete(record)
    _after_change(db, user, record.id, newest.id if newest else None)
    db.commit()


def history(
    db: Session, user: User, start: date | None = None, end: date | None = None
) -> list[ProgressRecord]:
    query = select(ProgressRecord).where(ProgressRecord.user_id == user.id)
    if start is not None:
        query = query.where(ProgressRecord.recorded_on >= start)
    if end is not None:
        query = query.where(ProgressRecord.recorded_on <= end)
    return list(db.scalars(query.order_by(ProgressRecord.recorded_on)))


def to_response(record: ProgressRecord) -> ProgressRecordResponse:
    return ProgressRecordResponse.model_validate(record, from_attributes=True)


def to_saved(record: ProgressRecord, profile_updated: bool) -> SavedProgressRecord:
    return SavedProgressRecord(**to_response(record).model_dump(), profile_updated=profile_updated)


def _period_rows(
    kind: PeriodKind,
    periods: list[tuple[date, date]],
    weights: list[tuple[date, float]],
    intake: list[DayIntake],
) -> list[PeriodSummaryResponse]:
    return [
        PeriodSummaryResponse(
            start=row.start,
            end=row.end,
            check_ins=row.check_ins,
            average_weight_kg=row.average_weight_kg,
            weight_change_kg=row.weight_change_kg,
            logged_days=row.logged_days,
            average_kcal=row.average_kcal,
            average_protein_g=row.average_protein_g,
        )
        for row in summarise_periods(kind, periods, weights, intake)
    ]


def summary(db: Session, user: User, today: date | None = None) -> ProgressSummary:
    """Goal completion, and the last 8 weeks and 6 months of weight and intake. `today` is
    the user's local date; the server's UTC date when left out."""
    today = min(today or latest_local_date(), latest_local_date())
    records = history(db, user, end=today)
    goal = None
    if records and user.profile is not None:
        first, last = records[0], records[-1]
        progress = goal_progress(first.weight_kg, last.weight_kg, user.profile.target_weight_kg)
        goal = GoalProgressResponse(
            direction=progress.direction,
            start_date=first.recorded_on,
            start_weight_kg=first.weight_kg,
            current_date=last.recorded_on,
            current_weight_kg=last.weight_kg,
            target_weight_kg=user.profile.target_weight_kg,
            change_kg=progress.change_kg,
            remaining_kg=progress.remaining_kg,
            completion_pct=progress.completion_pct,
            reached=progress.reached,
        )

    weeks = recent_periods(today, "week", WEEKS_SHOWN)
    months = recent_periods(today, "month", MONTHS_SHOWN)
    earliest = min(weeks[-1][0], months[-1][0])
    intake = [
        DayIntake(day, totals.kcal, totals.protein_g)
        for day, (totals, _) in diary_service.daily_totals(db, user, earliest, today).items()
    ]
    weights = [(record.recorded_on, record.weight_kg) for record in records]
    targets = diary_service.targets(user)
    return ProgressSummary(
        goal=goal,
        target_kcal=targets.kcal if targets else None,
        weeks=_period_rows("week", weeks, weights, intake),
        months=_period_rows("month", months, weights, intake),
    )
