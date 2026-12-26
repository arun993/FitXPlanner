"""Goal completion and weekly or monthly summaries (app/calculators/progress.py)."""

from datetime import date

import pytest

from app.calculators.progress import (
    DayIntake,
    goal_progress,
    period_start,
    recent_periods,
    summarise_periods,
)

# --- Goal completion -----------------------------------------------------------------------


def test_weight_loss_completion_is_the_share_of_the_distance_covered() -> None:
    progress = goal_progress(start_kg=82, current_kg=79, target_kg=76)
    assert progress.direction == "lose"
    assert (progress.change_kg, progress.remaining_kg) == (-3, -3)
    assert progress.completion_pct == 50
    assert progress.reached is False


def test_weight_gain_completion() -> None:
    progress = goal_progress(start_kg=52, current_kg=53, target_kg=56)
    assert (progress.direction, progress.completion_pct, progress.remaining_kg) == ("gain", 25, 3)


@pytest.mark.parametrize(
    ("current", "completion", "reached", "remaining"),
    [
        (84, 0, False, -8),  # moved the wrong way: 0 %, never negative
        (76, 100, True, 0),
        (74.5, 100, True, 0),  # passed the target: 100 %, nothing left
    ],
)
def test_completion_is_clamped(
    current: float, completion: float, reached: bool, remaining: float
) -> None:
    progress = goal_progress(start_kg=82, current_kg=current, target_kg=76)
    assert (progress.completion_pct, progress.reached, progress.remaining_kg) == (
        completion,
        reached,
        remaining,
    )


def test_keeping_the_weight_has_no_percentage_but_a_band() -> None:
    near = goal_progress(start_kg=60, current_kg=60.8, target_kg=60.2)
    assert (near.direction, near.completion_pct, near.reached) == ("maintain", None, True)
    assert near.remaining_kg == -0.6
    far = goal_progress(start_kg=60, current_kg=62, target_kg=60)
    assert far.reached is False


def test_weights_must_be_positive() -> None:
    with pytest.raises(ValueError):
        goal_progress(0, 60, 60)


# --- Periods -------------------------------------------------------------------------------


def test_weeks_start_on_monday_and_months_on_the_first() -> None:
    friday = date(2026, 12, 25)
    assert period_start(friday, "week") == date(2026, 12, 21)
    assert period_start(date(2026, 12, 21), "week") == date(2026, 12, 21)
    assert period_start(friday, "month") == date(2026, 12, 1)


def test_recent_periods_run_back_from_today_and_the_current_one_ends_today() -> None:
    assert recent_periods(date(2026, 12, 25), "week", 3) == [
        (date(2026, 12, 21), date(2026, 12, 25)),
        (date(2026, 12, 14), date(2026, 12, 20)),
        (date(2026, 12, 7), date(2026, 12, 13)),
    ]
    # Across a new year, and months of different lengths.
    assert recent_periods(date(2027, 3, 10), "month", 4) == [
        (date(2027, 3, 1), date(2027, 3, 10)),
        (date(2027, 2, 1), date(2027, 2, 28)),
        (date(2027, 1, 1), date(2027, 1, 31)),
        (date(2026, 12, 1), date(2026, 12, 31)),
    ]
    assert recent_periods(date(2026, 12, 25), "week", 0) == []
    with pytest.raises(ValueError):
        recent_periods(date(2026, 12, 25), "week", -1)


def test_period_summaries_average_weight_and_intake() -> None:
    periods = recent_periods(date(2026, 12, 25), "week", 3)
    weights = [
        (date(2026, 11, 30), 80.0),  # before the oldest week: its change starts here
        (date(2026, 12, 8), 79.6),
        (date(2026, 12, 12), 79.2),
        (date(2026, 12, 22), 78.9),
        (date(2026, 12, 24), 78.5),
    ]
    intake = [
        DayIntake(date(2026, 12, 22), 1800, 90),
        DayIntake(date(2026, 12, 23), 2000, 110),
        DayIntake(date(2026, 12, 9), 1700, 70),
    ]
    this_week, last_week, before = summarise_periods("week", periods, weights, intake)

    assert (this_week.check_ins, this_week.average_weight_kg) == (2, 78.7)
    # The last check-in of the week minus the last one before it (79.2 on 12 December).
    assert this_week.weight_change_kg == -0.7
    assert (this_week.logged_days, this_week.average_kcal, this_week.average_protein_g) == (
        2,
        1900,
        100,
    )
    assert (last_week.check_ins, last_week.average_weight_kg, last_week.weight_change_kg) == (
        0,
        None,
        None,
    )
    assert (last_week.logged_days, last_week.average_kcal) == (0, None)
    assert (before.average_weight_kg, before.weight_change_kg) == (79.4, -0.8)
    assert before.average_kcal == 1700


def test_the_first_check_in_has_no_change() -> None:
    periods = recent_periods(date(2026, 12, 25), "month", 1)
    (month,) = summarise_periods("month", periods, [(date(2026, 12, 3), 61.0)], [])
    assert (month.check_ins, month.weight_change_kg) == (1, None)
