"""Workout plans (app/calculators/workout.py) on the real exercise library (app/data)."""

from itertools import product

import pytest

from app.calculators.workout import (
    ALLOWED_DAYS,
    BEGINNER_DAY,
    FULL_A,
    FULL_B,
    LEGS,
    LOWER,
    MAX_EXERCISES,
    MIN_EXERCISES,
    PULL_DAY,
    PUSH,
    RANK,
    UPPER,
    ExerciseInfo,
    InvalidWorkoutRequestError,
    WorkoutRequest,
    _ranked,
    build_plan,
    check_split,
    exercise_seconds,
    prescribe,
    recommended_split,
)
from app.core.enums import Equipment as Q
from app.core.enums import ExperienceLevel as X
from app.core.enums import FitnessGoal as G
from app.core.enums import MovementPattern as P
from app.core.enums import SplitType as S
from app.data.exercises import EXERCISES

LIBRARY = [
    ExerciseInfo(
        index,
        spec.name,
        spec.primary,
        spec.pattern,
        spec.difficulty,
        spec.equipment,
        spec.needs,
        spec.compound,
        spec.timed,
        spec.unilateral,
        spec.regression,
    )
    for index, spec in enumerate(EXERCISES, start=1)
]
BY_ID = {exercise.id: exercise for exercise in LIBRARY}
BY_NAME = {exercise.name: exercise for exercise in LIBRARY}
GYM = frozenset(Q) - {Q.BODYWEIGHT}
NONE: frozenset[Q] = frozenset()
DUMBBELLS = frozenset({Q.DUMBBELL})


def plan(
    goal: G = G.MUSCLE_BUILDING,
    experience: X = X.INTERMEDIATE,
    days: int = 3,
    minutes: int = 60,
    equipment: frozenset[Q] = GYM,
    split: S | None = None,
    cap: X | None = None,
):
    return build_plan(
        WorkoutRequest(goal, experience, days, minutes, equipment, split, cap), LIBRARY
    )


def names(day) -> list[str]:  # noqa: ANN001
    return [BY_ID[item.exercise_id].name for item in day.exercises]


# --- The library ---------------------------------------------------------------------------


def test_the_library_is_well_formed() -> None:
    assert len({spec.slug for spec in EXERCISES}) == len(EXERCISES)
    assert len({spec.name for spec in EXERCISES}) == len(EXERCISES)
    for spec in EXERCISES:
        assert len(spec.name) <= 100 and len(spec.slug) <= 100
        assert Q.BODYWEIGHT not in spec.needs, spec.slug
        assert 2 <= len(spec.steps) <= 5, spec.slug
        assert all(step.endswith(".") for step in spec.steps), spec.slug
        assert len(spec.secondary or "") <= 200
        if spec.timed:
            assert spec.pattern in (P.CORE, P.CARDIO, P.SQUAT), spec.slug
        if spec.regression:
            assert spec.difficulty is X.BEGINNER and spec.compound, spec.slug


@pytest.mark.parametrize(
    "template", [FULL_A, FULL_B, BEGINNER_DAY, UPPER, LOWER, PUSH, PULL_DAY, LEGS]
)
def test_every_slot_has_an_exercise_in_a_gym_even_for_beginners(template) -> None:  # noqa: ANN001
    for slot in template.slots:
        assert _ranked(slot, LIBRARY, GYM | {Q.BODYWEIGHT}, X.BEGINNER, X.BEGINNER), slot.key


def test_a_beginner_with_no_equipment_still_gets_the_main_movements() -> None:
    for slot in BEGINNER_DAY.slots:
        found = _ranked(slot, LIBRARY, frozenset({Q.BODYWEIGHT}), X.BEGINNER, X.BEGINNER)
        assert bool(found) == (slot.key != "v-push"), slot.key  # pike push-ups are harder


# --- Splits ----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("experience", "days", "split"),
    [
        (X.BEGINNER, 2, S.BEGINNER),
        (X.BEGINNER, 3, S.BEGINNER),
        (X.BEGINNER, 4, S.UPPER_LOWER),
        (X.INTERMEDIATE, 3, S.FULL_BODY),
        (X.INTERMEDIATE, 4, S.UPPER_LOWER),
        (X.ADVANCED, 5, S.PUSH_PULL_LEGS),
        (X.ADVANCED, 6, S.PUSH_PULL_LEGS),
    ],
)
def test_recommended_split(experience: X, days: int, split: S) -> None:
    assert recommended_split(experience, days) is split
    assert plan(experience=experience, days=days).split is split


def test_a_split_must_suit_the_days() -> None:
    with pytest.raises(InvalidWorkoutRequestError, match="works with 3, 5 or 6 days a week"):
        check_split(S.PUSH_PULL_LEGS, 4)
    with pytest.raises(InvalidWorkoutRequestError, match="works with 2 to 6 days a week"):
        plan(days=1, split=S.UPPER_LOWER)
    with pytest.raises(InvalidWorkoutRequestError, match="1 to 6 training days"):
        plan(days=7)
    with pytest.raises(InvalidWorkoutRequestError, match="15 to 180 minutes"):
        plan(minutes=10)


def test_day_layouts() -> None:
    assert [d.title.split(":")[0] for d in plan(days=6, split=S.PUSH_PULL_LEGS).days] == [
        "Push A", "Pull A", "Legs A", "Push B", "Pull B", "Legs B",
    ]  # fmt: skip
    assert [d.focus for d in plan(days=5, split=S.PUSH_PULL_LEGS).days] == [
        "push", "pull", "legs", "upper", "lower",
    ]  # fmt: skip
    assert [d.title.split(":")[0] for d in plan(days=3, split=S.PUSH_PULL_LEGS).days] == [
        "Push", "Pull", "Legs",
    ]  # fmt: skip
    assert [d.weekday for d in plan(days=3).days] == [0, 2, 4]  # Monday, Wednesday, Friday
    assert plan(days=6, split=S.PUSH_PULL_LEGS).name == "Push/Pull/Legs, 6 days a week"
    assert plan(days=1, experience=X.BEGINNER).name == "Beginner full body, 1 day a week"


# --- Every combination ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("split", "equipment", "experience", "goal"),
    list(
        product(
            list(S),
            [NONE, DUMBBELLS, frozenset({Q.RESISTANCE_BAND, Q.PULL_UP_BAR}), GYM],
            list(X),
            [G.MUSCLE_BUILDING, G.WEIGHT_LOSS, G.GENERAL_FITNESS],
        )
    ),
)
def test_every_plan_is_doable_with_what_the_user_has(
    split: S, equipment: frozenset[Q], experience: X, goal: G
) -> None:
    for days in sorted(ALLOWED_DAYS[split]):
        for minutes in (20, 45, 90):
            draft = plan(goal, experience, days, minutes, equipment, split)
            assert len(draft.days) == days
            assert [d.day_number for d in draft.days] == list(range(1, days + 1))
            assert sorted({d.weekday for d in draft.days}) == [d.weekday for d in draft.days]
            for day in draft.days:
                chosen = [BY_ID[item.exercise_id] for item in day.exercises]
                assert MIN_EXERCISES <= len(chosen) <= MAX_EXERCISES, day.title
                assert len({e.id for e in chosen}) == len(chosen), day.title
                for exercise in chosen:
                    assert exercise.needs <= equipment, exercise.name
                    assert RANK[exercise.difficulty] <= RANK[experience], exercise.name
                if day.estimated_minutes > minutes:
                    assert any("minutes" in note for note in draft.notes)
                assert len(day.title) <= 100


# --- Choosing exercises --------------------------------------------------------------------


def test_beginners_in_a_gym_start_on_machines_and_dumbbells() -> None:
    first = names(plan(experience=X.BEGINNER, days=2, goal=G.GENERAL_FITNESS).days[0])
    assert first[:3] == ["Leg press", "Machine chest press", "Assisted pull-up machine"]


def test_experienced_lifters_get_free_weights_and_no_easier_versions() -> None:
    upper = names(plan(days=4).days[0])
    assert upper[:4] == [
        "Barbell bench press",
        "Barbell bent-over row",
        "Barbell overhead press",
        "Chin-up",
    ]
    home = plan(days=3, equipment=NONE, experience=X.ADVANCED)
    every = {name for day in home.days for name in names(day)}
    assert not every & {"Knee push-up", "Incline push-up", "Chair squat"}


def test_a_slot_that_comes_back_rotates_to_another_exercise() -> None:
    days = plan(days=6, split=S.PUSH_PULL_LEGS, experience=X.ADVANCED).days
    assert names(days[0])[0] != names(days[3])[0]  # Push A and Push B start differently
    assert names(days[2])[0] == "Barbell back squat"
    assert names(days[5])[0] == "Barbell front squat"


def test_with_weights_the_plan_rotates_between_weighted_exercises() -> None:
    days = plan(goal=G.WEIGHT_LOSS, days=3, minutes=30, equipment=DUMBBELLS).days
    assert names(days[0])[0] == names(days[2])[0] == "Goblet squat"


def test_a_difficulty_cap_keeps_exercises_simple() -> None:
    draft = plan(experience=X.ADVANCED, days=4, cap=X.BEGINNER)
    for day in draft.days:
        assert all(BY_ID[i.exercise_id].difficulty is X.BEGINNER for i in day.exercises)


def test_missing_equipment_is_explained() -> None:
    draft = plan(experience=X.BEGINNER, equipment=NONE, minutes=60)
    assert draft.notes == (
        "No overhead press exercise fits your equipment, so the plan leaves it out. "
        "Dumbbells, gym machines or a resistance band would add one.",
    )
    assert plan(experience=X.BEGINNER, equipment=DUMBBELLS, minutes=60).notes == ()
    # With no time left for it, a missing exercise is not worth a note.
    assert plan(experience=X.BEGINNER, equipment=NONE, minutes=45).notes == ()


def test_unilateral_exercises_say_reps_are_for_each_side() -> None:
    day = plan(experience=X.BEGINNER, equipment=NONE, minutes=45).days[0]
    notes = {BY_ID[item.exercise_id].name: item.note for item in day.exercises}
    assert notes["Bicycle crunch"] == "Reps are for each side."
    assert notes["Bodyweight squat"] is None


# --- Sets, reps, rest and time -------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "goal", "experience", "expected"),
    [
        ("Barbell back squat", G.MUSCLE_BUILDING, X.INTERMEDIATE, (4, 6, 10, 120)),
        ("Goblet squat", G.WEIGHT_GAIN, X.BEGINNER, (3, 8, 12, 90)),
        ("Dumbbell lateral raise", G.MUSCLE_BUILDING, X.ADVANCED, (3, 10, 15, 60)),
        ("Goblet squat", G.WEIGHT_LOSS, X.INTERMEDIATE, (3, 10, 15, 60)),
        ("Dumbbell biceps curl", G.WEIGHT_LOSS, X.BEGINNER, (2, 12, 15, 45)),
        ("Push-up", G.GENERAL_FITNESS, X.BEGINNER, (2, 10, 12, 75)),
        ("Push-up", G.WEIGHT_MAINTENANCE, X.INTERMEDIATE, (3, 8, 12, 90)),
        ("Plank", G.MUSCLE_BUILDING, X.BEGINNER, (2, 20, 30, 45)),
        ("Plank", G.WEIGHT_LOSS, X.ADVANCED, (3, 45, 60, 45)),
        ("Jumping jack", G.WEIGHT_LOSS, X.BEGINNER, (3, 20, 30, 30)),
    ],
)
def test_prescriptions(name: str, goal: G, experience: X, expected: tuple) -> None:
    p = prescribe(BY_NAME[name], goal, experience)
    assert (p.sets, p.reps_min, p.reps_max, p.rest_seconds) == expected


def test_time_estimate() -> None:
    squat = BY_NAME["Barbell back squat"]
    # 60 s to set up, then 4 sets of 10 reps at 3 s and 120 s of rest.
    assert exercise_seconds(squat, prescribe(squat, G.MUSCLE_BUILDING, X.INTERMEDIATE)) == 660
    lunge = BY_NAME["Reverse lunge"]  # each side: twice the work
    assert exercise_seconds(
        lunge, prescribe(lunge, G.GENERAL_FITNESS, X.INTERMEDIATE)
    ) == 60 + 3 * (72 + 90)


@pytest.mark.parametrize("minutes", [30, 45, 60, 90])
def test_sessions_fit_the_time_and_longer_ones_hold_more(minutes: int) -> None:
    draft = plan(days=3, minutes=minutes)
    assert all(day.estimated_minutes <= minutes for day in draft.days)
    if minutes > 30:
        shorter = plan(days=3, minutes=minutes - 15)
        assert len(draft.days[0].exercises) >= len(shorter.days[0].exercises)


def test_short_sessions_use_fewer_sets_and_shorter_rests() -> None:
    draft = plan(days=1, minutes=15, experience=X.ADVANCED)
    assert len(draft.days[0].exercises) == MIN_EXERCISES
    for item in draft.days[0].exercises:
        assert item.prescription.sets <= 2 and item.prescription.rest_seconds <= 60
    assert (draft.days[0].estimated_minutes, draft.notes) == (15, ())
    longer = plan(days=1, minutes=15, goal=G.MUSCLE_BUILDING, experience=X.BEGINNER, equipment=NONE)
    if longer.days[0].estimated_minutes > 15:
        assert longer.notes[-1].startswith("Sessions take about")


def test_weight_loss_adds_conditioning_when_there_is_time() -> None:
    day = plan(goal=G.WEIGHT_LOSS, days=2, minutes=90, equipment=NONE).days[0]
    assert BY_ID[day.exercises[-1].exercise_id].pattern is P.CARDIO
    assert all(
        BY_ID[i.exercise_id].pattern is not P.CARDIO
        for i in plan(goal=G.MUSCLE_BUILDING, days=2, minutes=90).days[0].exercises
    )
