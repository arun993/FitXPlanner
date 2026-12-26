"""Workout plans: the split, each day's exercises, sets, reps, rest and session time.

Pure functions on plain data (standard library and `app.core.enums` only). The generator:

1. Picks a split for the days per week and experience, or checks the one the user chose.
2. Lays out the training days from day templates. Each template is an ordered list of slots
   ("a squat", "a horizontal pull", "a biceps exercise"); earlier slots matter more.
3. Fills each slot with an exercise the user can do with their equipment and at their
   level, preferring compound lifts for main slots and rotating to another exercise when a
   slot comes back on a later day.
4. Gives each exercise sets, reps and rest for the goal and experience, and keeps adding
   slots while the estimated session time fits the minutes the user has.

Prescriptions are simplified from general guidance for healthy adults:
- American College of Sports Medicine. Progression models in resistance training for
  healthy adults. Med Sci Sports Exerc. 2009;41(3):687-708 (novices 8-12 reps, 1-3 sets;
  hypertrophy 6-12 reps with 1-2 minutes' rest; endurance 10-15+ reps with short rests).
- World Health Organization. Guidelines on physical activity and sedentary behaviour,
  2020 (muscle-strengthening activities on two or more days a week).
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace

from app.core.enums import (
    Equipment,
    ExperienceLevel,
    FitnessGoal,
    MovementPattern,
    MuscleGroup,
    SplitType,
)

P = MovementPattern
M = MuscleGroup
Q = Equipment

MIN_DAYS, MAX_DAYS = 1, 6
MIN_MINUTES, MAX_MINUTES = 15, 180
MIN_EXERCISES = 3
MAX_EXERCISES = 8

# Time model: a warm-up, a minute to set up each exercise, about 3 s per rep.
WARM_UP_S = 5 * 60
SHORT_WARM_UP_S = 3 * 60  # sessions under 30 minutes
SETUP_S = 60
SECONDS_PER_REP = 3
# Short sessions: at most 2 sets and this much rest, so three exercises still fit.
COMPACT_SETS = 2
COMPACT_REST_S = 60
# Say an exercise is missing for lack of equipment only when this much time was left.
MISSING_NOTE_MINUTES = 5

RANK = {ExperienceLevel.BEGINNER: 0, ExperienceLevel.INTERMEDIATE: 1, ExperienceLevel.ADVANCED: 2}

SPLIT_LABELS = {
    SplitType.BEGINNER: "Beginner full body",
    SplitType.FULL_BODY: "Full body",
    SplitType.UPPER_LOWER: "Upper/Lower",
    SplitType.PUSH_PULL_LEGS: "Push/Pull/Legs",
}
ALLOWED_DAYS: dict[SplitType, frozenset[int]] = {
    SplitType.BEGINNER: frozenset({1, 2, 3, 4}),
    SplitType.FULL_BODY: frozenset({1, 2, 3, 4}),
    SplitType.UPPER_LOWER: frozenset({2, 3, 4, 5, 6}),
    SplitType.PUSH_PULL_LEGS: frozenset({3, 5, 6}),
}
# Training days spread over the week (0 = Monday), with rest days between where possible.
WEEKDAYS: dict[int, tuple[int, ...]] = {
    1: (0,),
    2: (0, 3),
    3: (0, 2, 4),
    4: (0, 1, 3, 4),
    5: (0, 1, 2, 4, 5),
    6: (0, 1, 2, 3, 4, 5),
}
# Which equipment a lifter at each level is steered towards first. Beginners start on
# machines and dumbbells, which are easier to learn; experienced lifters on free weights.
EQUIPMENT_PREFERENCE: dict[ExperienceLevel, tuple[Equipment, ...]] = {
    ExperienceLevel.BEGINNER: (
        Q.MACHINE,
        Q.DUMBBELL,
        Q.CABLE,
        Q.RESISTANCE_BAND,
        Q.PULL_UP_BAR,
        Q.BODYWEIGHT,
        Q.KETTLEBELL,
        Q.BENCH,
        Q.BARBELL,
    ),  # fmt: skip
    ExperienceLevel.INTERMEDIATE: (
        Q.BARBELL,
        Q.DUMBBELL,
        Q.PULL_UP_BAR,
        Q.CABLE,
        Q.KETTLEBELL,
        Q.MACHINE,
        Q.RESISTANCE_BAND,
        Q.BENCH,
        Q.BODYWEIGHT,
    ),  # fmt: skip
    ExperienceLevel.ADVANCED: (
        Q.BARBELL,
        Q.DUMBBELL,
        Q.PULL_UP_BAR,
        Q.KETTLEBELL,
        Q.CABLE,
        Q.MACHINE,
        Q.RESISTANCE_BAND,
        Q.BENCH,
        Q.BODYWEIGHT,
    ),  # fmt: skip
}
EQUIPMENT_NAMES = {
    Q.DUMBBELL: "dumbbells",
    Q.BARBELL: "a barbell",
    Q.BENCH: "a bench",
    Q.MACHINE: "gym machines",
    Q.CABLE: "a cable machine",
    Q.RESISTANCE_BAND: "a resistance band",
    Q.KETTLEBELL: "a kettlebell",
    Q.PULL_UP_BAR: "a pull-up bar",
}
MUSCLE_NAMES = {
    M.CHEST: "chest",
    M.BACK: "back",
    M.SHOULDERS: "shoulders",
    M.BICEPS: "biceps",
    M.TRICEPS: "triceps",
    M.FOREARMS: "forearms",
    M.QUADRICEPS: "quads",
    M.HAMSTRINGS: "hamstrings",
    M.GLUTES: "glutes",
    M.CALVES: "calves",
    M.CORE: "core",
    M.FULL_BODY: "conditioning",
}


class InvalidWorkoutRequestError(ValueError):
    """The request cannot make a plan, for example Push/Pull/Legs on 2 days."""


@dataclass(frozen=True, slots=True)
class ExerciseInfo:
    id: int
    name: str
    primary: MuscleGroup
    pattern: MovementPattern
    difficulty: ExperienceLevel
    equipment: Equipment  # the main piece
    needs: frozenset[Equipment]  # everything required; empty for bodyweight
    compound: bool = False
    timed: bool = False
    unilateral: bool = False
    regression: bool = False  # an easier version, e.g. knee push-up


@dataclass(frozen=True, slots=True)
class WorkoutRequest:
    goal: FitnessGoal
    experience: ExperienceLevel
    days_per_week: int
    session_minutes: int
    equipment: frozenset[Equipment]
    split: SplitType | None = None  # None: the recommended split
    # The hardest exercises allowed, when lower than the experience (e.g. in pregnancy).
    max_difficulty: ExperienceLevel | None = None


@dataclass(frozen=True, slots=True)
class Prescription:
    sets: int
    reps_min: int  # seconds for timed exercises
    reps_max: int
    rest_seconds: int


@dataclass(frozen=True, slots=True)
class PlannedExercise:
    exercise_id: int
    prescription: Prescription
    note: str | None


@dataclass(frozen=True, slots=True)
class PlannedDay:
    day_number: int
    title: str
    focus: str
    weekday: int  # 0 = Monday
    estimated_minutes: int
    exercises: tuple[PlannedExercise, ...]


@dataclass(frozen=True, slots=True)
class WorkoutDraft:
    split: SplitType
    name: str
    days: tuple[PlannedDay, ...]
    notes: tuple[str, ...]


# --- Splits and day templates ------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Slot:
    key: str
    label: str  # for notes: "No {label} exercise fits..."
    patterns: tuple[MovementPattern, ...]
    muscles: tuple[MuscleGroup, ...] | None = None  # the first is preferred
    main: bool = False  # prefers compound exercises
    isolation: bool = False  # compound exercises do not count


SQUAT = Slot("squat", "squat", (P.SQUAT,), (M.QUADRICEPS, M.GLUTES), main=True)
HINGE = Slot("hinge", "hip hinge", (P.HINGE,), (M.HAMSTRINGS, M.GLUTES), main=True)
LUNGE = Slot("lunge", "lunge", (P.LUNGE,))
H_PUSH = Slot("h-push", "chest press", (P.HORIZONTAL_PUSH,), (M.CHEST,), main=True)
V_PUSH = Slot("v-push", "overhead press", (P.VERTICAL_PUSH,), (M.SHOULDERS,), main=True)
H_PULL = Slot("h-pull", "row", (P.HORIZONTAL_PULL,), (M.BACK,), main=True)
V_PULL = Slot("v-pull", "vertical pull", (P.VERTICAL_PULL,), (M.BACK,), main=True)
PULL = Slot("pull", "pulling", (P.HORIZONTAL_PULL, P.VERTICAL_PULL), (M.BACK,), main=True)
CORE = Slot("core", "core", (P.CORE,), (M.CORE,))
BICEPS = Slot("biceps", "biceps", (P.ISOLATION,), (M.BICEPS,))
TRICEPS = Slot("triceps", "triceps", (P.ISOLATION, P.HORIZONTAL_PUSH), (M.TRICEPS,))
SIDE_DELTS = Slot("side-delts", "lateral raise", (P.ISOLATION,), (M.SHOULDERS,))
REAR_DELTS = Slot(
    "rear-delts", "rear shoulder", (P.HORIZONTAL_PULL,), (M.SHOULDERS,), isolation=True
)
CHEST_FLY = Slot("chest-fly", "chest fly", (P.ISOLATION,), (M.CHEST,))
QUADS = Slot("quads", "quadriceps", (P.ISOLATION, P.SQUAT), (M.QUADRICEPS,), isolation=True)
HAMSTRINGS = Slot("hamstrings", "hamstring curl", (P.ISOLATION,), (M.HAMSTRINGS,))
CALVES = Slot("calves", "calf", (P.ISOLATION,), (M.CALVES,))
GLUTES = Slot("glutes", "glute", (P.ISOLATION,), (M.GLUTES,))
CONDITIONING = Slot("conditioning", "conditioning", (P.CARDIO,))
# Used only when a day would have fewer than MIN_EXERCISES (little equipment).
FALLBACK = (CORE, GLUTES, CALVES, CONDITIONING, CORE)


@dataclass(frozen=True, slots=True)
class DayTemplate:
    label: str
    focus: str
    slots: tuple[Slot, ...]


FULL_A = DayTemplate(
    "Full body", "full_body", (SQUAT, H_PUSH, H_PULL, HINGE, V_PUSH, CORE, BICEPS, TRICEPS)
)
FULL_B = DayTemplate(
    "Full body", "full_body", (HINGE, H_PUSH, V_PULL, LUNGE, V_PUSH, CORE, CALVES, REAR_DELTS)
)
BEGINNER_DAY = DayTemplate(
    "Beginner full body", "full_body", (SQUAT, H_PUSH, PULL, HINGE, CORE, V_PUSH, LUNGE)
)
UPPER = DayTemplate(
    "Upper body",
    "upper",
    (H_PUSH, H_PULL, V_PUSH, V_PULL, SIDE_DELTS, BICEPS, TRICEPS, REAR_DELTS),
)
LOWER = DayTemplate(
    "Lower body", "lower", (SQUAT, HINGE, LUNGE, HAMSTRINGS, CALVES, CORE, QUADS, GLUTES)
)
PUSH = DayTemplate(
    "Push", "push", (H_PUSH, V_PUSH, H_PUSH, SIDE_DELTS, TRICEPS, CHEST_FLY, TRICEPS)
)
PULL_DAY = DayTemplate("Pull", "pull", (V_PULL, H_PULL, H_PULL, REAR_DELTS, BICEPS, BICEPS, CORE))
LEGS = DayTemplate("Legs", "legs", (SQUAT, HINGE, LUNGE, QUADS, HAMSTRINGS, CALVES, CORE))


def recommended_split(experience: ExperienceLevel, days: int) -> SplitType:
    if experience is ExperienceLevel.BEGINNER:
        return SplitType.BEGINNER if days <= 3 else SplitType.UPPER_LOWER
    if days <= 3:
        return SplitType.FULL_BODY
    if days == 4:
        return SplitType.UPPER_LOWER
    return SplitType.PUSH_PULL_LEGS


def _allowed_text(split: SplitType) -> str:
    days = sorted(ALLOWED_DAYS[split])
    if days == list(range(days[0], days[-1] + 1)):
        return f"{days[0]} to {days[-1]} days"
    return f"{', '.join(map(str, days[:-1]))} or {days[-1]} days"


def check_split(split: SplitType, days: int) -> None:
    if days not in ALLOWED_DAYS[split]:
        raise InvalidWorkoutRequestError(
            f"{SPLIT_LABELS[split]} works with {_allowed_text(split)} a week. "
            f"Choose another split for {days} day{'s' if days != 1 else ''}."
        )


def day_templates(split: SplitType, days: int) -> list[DayTemplate]:
    check_split(split, days)
    if split is SplitType.BEGINNER:
        return [BEGINNER_DAY] * days
    if split is SplitType.FULL_BODY:
        return [FULL_A, FULL_B, FULL_A, FULL_B][:days]
    if split is SplitType.UPPER_LOWER:
        return [UPPER, LOWER, UPPER, LOWER, UPPER, LOWER][:days]
    if days == 5:
        return [PUSH, PULL_DAY, LEGS, UPPER, LOWER]
    return [PUSH, PULL_DAY, LEGS, PUSH, PULL_DAY, LEGS][:days]


# --- Prescriptions -----------------------------------------------------------------------

_HYPERTROPHY = {FitnessGoal.MUSCLE_BUILDING, FitnessGoal.WEIGHT_GAIN}

# (sets, reps_min, reps_max, rest_seconds) for (compound, beginner)
_TABLES: dict[str, dict[tuple[bool, bool], tuple[int, int, int, int]]] = {
    "hypertrophy": {
        (True, False): (4, 6, 10, 120),
        (True, True): (3, 8, 12, 90),
        (False, False): (3, 10, 15, 60),
        (False, True): (2, 10, 15, 60),
    },
    "fat_loss": {
        (True, False): (3, 10, 15, 60),
        (True, True): (2, 12, 15, 60),
        (False, False): (2, 12, 15, 45),
        (False, True): (2, 12, 15, 45),
    },
    "general": {
        (True, False): (3, 8, 12, 90),
        (True, True): (2, 10, 12, 75),
        (False, False): (2, 10, 15, 60),
        (False, True): (2, 10, 15, 60),
    },
}
_HOLD_SECONDS = {
    ExperienceLevel.BEGINNER: (20, 30),
    ExperienceLevel.INTERMEDIATE: (30, 45),
    ExperienceLevel.ADVANCED: (45, 60),
}


def prescribe(
    exercise: ExerciseInfo, goal: FitnessGoal, experience: ExperienceLevel
) -> Prescription:
    beginner = experience is ExperienceLevel.BEGINNER
    if exercise.pattern is P.CARDIO:
        low, high = (20, 30) if beginner else (30, 40)
        return Prescription(3 if beginner else 4, low, high, 30)
    if exercise.timed:
        low, high = _HOLD_SECONDS[experience]
        return Prescription(2 if beginner else 3, low, high, 45)
    if goal in _HYPERTROPHY:
        table = _TABLES["hypertrophy"]
    elif goal is FitnessGoal.WEIGHT_LOSS:
        table = _TABLES["fat_loss"]
    else:
        table = _TABLES["general"]
    return Prescription(*table[(exercise.compound, beginner)])


def exercise_seconds(exercise: ExerciseInfo, prescription: Prescription) -> int:
    per_rep = 1 if exercise.timed else SECONDS_PER_REP
    work = prescription.reps_max * per_rep * (2 if exercise.unilateral else 1)
    return SETUP_S + prescription.sets * (work + prescription.rest_seconds)


def session_minutes(
    chosen: Sequence[tuple[ExerciseInfo, Prescription]], available_minutes: int
) -> int:
    warm_up = SHORT_WARM_UP_S if available_minutes < 30 else WARM_UP_S
    return math.ceil((warm_up + sum(exercise_seconds(e, p) for e, p in chosen)) / 60)


def _compact(prescription: Prescription) -> Prescription:
    return replace(
        prescription,
        sets=min(prescription.sets, COMPACT_SETS),
        rest_seconds=min(prescription.rest_seconds, COMPACT_REST_S),
    )


# --- Choosing exercises ------------------------------------------------------------------


def _fits_slot(slot: Slot, exercise: ExerciseInfo) -> bool:
    return (
        exercise.pattern in slot.patterns
        and (slot.muscles is None or exercise.primary in slot.muscles)
        and not (slot.isolation and exercise.compound)
    )


def _ranked(
    slot: Slot,
    library: Iterable[ExerciseInfo],
    available: frozenset[Equipment],
    experience: ExperienceLevel,
    cap: ExperienceLevel,
) -> list[ExerciseInfo]:
    """Exercises that can fill the slot, best first.

    Main slots take compound exercises when there are any. Experienced lifters get easier
    versions (knee push-ups) only when nothing else fits. Then the equipment the level is
    steered towards, then exercises at the user's level, then the name.
    """
    preference = EQUIPMENT_PREFERENCE[experience]
    level = RANK[experience]
    usable = [
        exercise
        for exercise in library
        if _fits_slot(slot, exercise)
        and exercise.needs <= available
        and RANK[exercise.difficulty] <= RANK[cap]
    ]
    if slot.main and any(exercise.compound for exercise in usable):
        usable = [exercise for exercise in usable if exercise.compound]
    if level > 0 and any(not exercise.regression for exercise in usable):
        usable = [exercise for exercise in usable if not exercise.regression]

    def score(exercise: ExerciseInfo) -> tuple:
        rank = RANK[exercise.difficulty]
        return (
            0 if (slot.muscles is None or exercise.primary is slot.muscles[0]) else 1,
            preference.index(exercise.equipment),
            # At your level, or one below for experienced lifters.
            0 if rank == level or (level == 2 and rank == 1) else 1,
            exercise.name,
        )

    ranked = sorted(usable, key=score)
    # With weights available, rotate between the weighted exercises only.
    if ranked and ranked[0].equipment is not Q.BODYWEIGHT:
        ranked = [exercise for exercise in ranked if exercise.equipment is not Q.BODYWEIGHT]
    return ranked


def _missing_note(
    slot: Slot, library: Sequence[ExerciseInfo], available: frozenset[Equipment], cap: int
) -> str:
    """Which single piece of equipment would make the slot possible."""
    options = sorted(
        {
            piece
            for exercise in library
            if _fits_slot(slot, exercise) and RANK[exercise.difficulty] <= cap
            for piece in exercise.needs - available
            if len(exercise.needs - available) == 1
        },
        key=lambda piece: list(EQUIPMENT_NAMES).index(piece),
    )
    text = f"No {slot.label} exercise fits your equipment, so the plan leaves it out."
    if options:
        names = [EQUIPMENT_NAMES[piece] for piece in options]
        joined = names[0] if len(names) == 1 else f"{', '.join(names[:-1])} or {names[-1]}"
        text += f" {joined[0].upper()}{joined[1:]} would add one."
    return text


def _title(label: str, letter: str | None, exercises: Sequence[ExerciseInfo]) -> str:
    muscles: list[str] = []
    for exercise in exercises:
        name = MUSCLE_NAMES[exercise.primary]
        if exercise.primary is not M.FULL_BODY and name not in muscles:
            muscles.append(name)
    head = f"{label} {letter}" if letter else label
    return f"{head}: {', '.join(muscles[:4])}"[:100]


def build_plan(request: WorkoutRequest, library: Sequence[ExerciseInfo]) -> WorkoutDraft:
    days = request.days_per_week
    if not MIN_DAYS <= days <= MAX_DAYS:
        raise InvalidWorkoutRequestError(f"Choose {MIN_DAYS} to {MAX_DAYS} training days a week.")
    if not MIN_MINUTES <= request.session_minutes <= MAX_MINUTES:
        raise InvalidWorkoutRequestError(
            f"Choose a session length of {MIN_MINUTES} to {MAX_MINUTES} minutes."
        )
    split = request.split or recommended_split(request.experience, days)
    templates = day_templates(split, days)
    available = request.equipment | {Q.BODYWEIGHT}
    cap = request.experience
    if request.max_difficulty is not None and RANK[request.max_difficulty] < RANK[cap]:
        cap = request.max_difficulty
    with_conditioning = request.goal is FitnessGoal.WEIGHT_LOSS

    label_counts = Counter(template.label for template in templates)
    label_seen: Counter[str] = Counter()
    slot_uses: Counter[str] = Counter()  # how often each slot was filled so far
    missing: dict[str, Slot] = {}
    planned_days: list[PlannedDay] = []
    over_time: list[int] = []

    for index, template in enumerate(templates):
        slots = template.slots + ((CONDITIONING,) if with_conditioning else ())
        chosen: list[tuple[ExerciseInfo, Prescription]] = []
        unfilled: list[Slot] = []
        for slot in slots:
            usable = _ranked(slot, library, available, request.experience, cap)
            if not usable:
                unfilled.append(slot)
                continue
            # Rotate: a slot filled before takes the next exercise in its list.
            start = slot_uses[slot.key] % len(usable)
            taken = {other.id for other, _ in chosen}
            rotation = usable[start:] + usable[:start]
            exercise = next((e for e in rotation if e.id not in taken), None)
            if exercise is None:
                continue  # a second slot of the same kind, with nothing else to offer
            trial = [*chosen, (exercise, prescribe(exercise, request.goal, request.experience))]
            if (
                len(chosen) >= MIN_EXERCISES
                and session_minutes(trial, request.session_minutes) > request.session_minutes
            ):
                continue
            chosen = trial
            slot_uses[slot.key] += 1
            if len(chosen) == MAX_EXERCISES:
                break
        for slot in FALLBACK:
            if len(chosen) >= MIN_EXERCISES:
                break
            taken = {other.id for other, _ in chosen}
            usable = _ranked(slot, library, available, request.experience, cap)
            exercise = next((e for e in usable if e.id not in taken), None)
            if exercise is not None:
                chosen.append((exercise, prescribe(exercise, request.goal, request.experience)))
        if not chosen:
            raise InvalidWorkoutRequestError("No exercise fits this plan.")

        minutes = session_minutes(chosen, request.session_minutes)
        if minutes > request.session_minutes:
            chosen = [(exercise, _compact(p)) for exercise, p in chosen]
            minutes = session_minutes(chosen, request.session_minutes)
        if minutes > request.session_minutes:
            over_time.append(minutes)
        # A missing exercise matters only if there was time left for it.
        if (
            len(chosen) < MAX_EXERCISES
            and minutes + MISSING_NOTE_MINUTES <= request.session_minutes
        ):
            for slot in unfilled:
                missing.setdefault(slot.key, slot)

        label_seen[template.label] += 1
        letter = (
            "ABCDEF"[label_seen[template.label] - 1] if label_counts[template.label] > 1 else None
        )
        planned_days.append(
            PlannedDay(
                day_number=index + 1,
                title=_title(template.label, letter, [exercise for exercise, _ in chosen]),
                focus=template.focus,
                weekday=WEEKDAYS[days][index],
                estimated_minutes=minutes,
                exercises=tuple(
                    PlannedExercise(
                        exercise.id,
                        prescription,
                        (
                            ("Seconds are" if exercise.timed else "Reps are") + " for each side."
                            if exercise.unilateral
                            else None
                        ),
                    )
                    for exercise, prescription in chosen
                ),
            )
        )

    notes = [_missing_note(slot, library, available, RANK[cap]) for slot in missing.values()]
    if over_time:
        notes.append(
            f"Sessions take about {max(over_time)} minutes, a little more than the "
            f"{request.session_minutes} you chose, so that each has at least "
            f"{MIN_EXERCISES} exercises."
        )
    return WorkoutDraft(
        split=split,
        name=f"{SPLIT_LABELS[split]}, {days} day{'s' if days != 1 else ''} a week",
        days=tuple(planned_days),
        notes=tuple(notes),
    )
