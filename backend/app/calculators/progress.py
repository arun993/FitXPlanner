"""Progress maths: goal completion and weekly or monthly summaries of weight and intake.

Pure functions on plain numbers and dates (standard library only), so they are easy to test.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal

Direction = Literal["lose", "gain", "maintain"]
PeriodKind = Literal["week", "month"]

# A goal closer than this to the starting weight is treated as keeping the weight.
MAINTAIN_GAP_KG = 0.5
# Keeping the weight counts as on target within this distance of the target.
MAINTAIN_BAND_KG = 1.0


@dataclass(frozen=True, slots=True)
class GoalProgress:
    direction: Direction
    change_kg: float  # current - start
    remaining_kg: float  # target - current; 0 once the target is reached or passed
    completion_pct: float | None  # None when keeping the weight
    reached: bool


def goal_progress(start_kg: float, current_kg: float, target_kg: float) -> GoalProgress:
    """How far the weight has moved from the start towards the target.

    Completion is the share of the distance from start to target covered so far, clamped to
    0..100 %: moving the wrong way counts as 0 % and passing the target as 100 %.
    """
    if min(start_kg, current_kg, target_kg) <= 0:
        raise ValueError("weights must be positive")
    gap = target_kg - start_kg
    change = round(current_kg - start_kg, 2)
    if abs(gap) < MAINTAIN_GAP_KG:
        off = round(target_kg - current_kg, 2)
        return GoalProgress("maintain", change, off, None, abs(off) <= MAINTAIN_BAND_KG)
    done = (current_kg - start_kg) / gap
    completion = round(min(max(done, 0.0), 1.0) * 100, 1)
    remaining = round(target_kg - current_kg, 2)
    reached = done >= 1
    return GoalProgress(
        "lose" if gap < 0 else "gain",
        change,
        0.0 if reached else remaining,
        completion,
        reached,
    )


# --- Periods -------------------------------------------------------------------------------


def period_start(day: date, kind: PeriodKind) -> date:
    """Weeks start on Monday (ISO 8601); months on the 1st."""
    if kind == "week":
        return day - timedelta(days=day.weekday())
    return day.replace(day=1)


def _next_start(start: date, kind: PeriodKind) -> date:
    if kind == "week":
        return start + timedelta(days=7)
    return date(start.year + start.month // 12, start.month % 12 + 1, 1)


def _previous_start(start: date, kind: PeriodKind) -> date:
    if kind == "week":
        return start - timedelta(days=7)
    return (start - timedelta(days=1)).replace(day=1)


def recent_periods(today: date, kind: PeriodKind, count: int) -> list[tuple[date, date]]:
    """The `count` periods up to the one containing `today`, newest first, as (first day,
    last day). The current period ends today, not at its calendar end."""
    if count < 0:
        raise ValueError("count cannot be negative")
    periods: list[tuple[date, date]] = []
    start = period_start(today, kind)
    for _ in range(count):
        end = min(_next_start(start, kind) - timedelta(days=1), today)
        periods.append((start, end))
        start = _previous_start(start, kind)
    return periods


@dataclass(frozen=True, slots=True)
class DayIntake:
    day: date
    kcal: float
    protein_g: float


@dataclass(frozen=True, slots=True)
class PeriodSummary:
    kind: PeriodKind
    start: date
    end: date
    check_ins: int
    average_weight_kg: float | None
    # The last check-in of the period minus the last one before it; None without either.
    weight_change_kg: float | None
    logged_days: int
    average_kcal: float | None  # over the days with diary entries
    average_protein_g: float | None


def summarise_periods(
    kind: PeriodKind,
    periods: Sequence[tuple[date, date]],
    weights: Sequence[tuple[date, float]],
    intake: Sequence[DayIntake],
) -> list[PeriodSummary]:
    """Weight and intake per period. `intake` has one row per day with diary entries.
    `weights` may include check-ins before the first period: the change of the oldest
    period is measured from the last of them."""
    ordered = sorted(weights)
    summaries = []
    for start, end in periods:
        inside = [kg for day, kg in ordered if start <= day <= end]
        before = [kg for day, kg in ordered if day < start]
        days = [row for row in intake if start <= row.day <= end]
        change = round(inside[-1] - before[-1], 2) if inside and before else None
        summaries.append(
            PeriodSummary(
                kind=kind,
                start=start,
                end=end,
                check_ins=len(inside),
                average_weight_kg=round(sum(inside) / len(inside), 2) if inside else None,
                weight_change_kg=change,
                logged_days=len(days),
                average_kcal=round(sum(r.kcal for r in days) / len(days), 1) if days else None,
                average_protein_g=(
                    round(sum(r.protein_g for r in days) / len(days), 1) if days else None
                ),
            )
        )
    return summaries
