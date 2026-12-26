"""Workout plans from the profile and the user's equipment, the exercise library, and
completed workouts.

The plan comes from `app/calculators/workout.py`: the goal and experience from the profile,
the days, session length, equipment and split from the request. A new plan replaces the old
one; completed workouts stay, with the day's title (D86). Every query is scoped to the user.
"""

from __future__ import annotations

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.calculators.workout import (
    WEEKDAYS,
    ExerciseInfo,
    InvalidWorkoutRequestError,
    Prescription,
    WorkoutRequest,
    build_plan,
    session_minutes,
)
from app.core.enums import Equipment, ExperienceLevel, MuscleGroup, SplitType
from app.core.exceptions import ConflictError, DomainValidationError, NotFoundError
from app.models import (
    Exercise,
    User,
    WorkoutPlan,
    WorkoutPlanDay,
    WorkoutPlanExercise,
    WorkoutSession,
)
from app.schemas.workout import (
    CompleteWorkoutRequest,
    ExerciseResponse,
    GenerateWorkoutRequest,
    PlannedExerciseResponse,
    WorkoutDayResponse,
    WorkoutPlanResponse,
    WorkoutSessionResponse,
)
from app.services import body_analysis_service

NO_PLAN = "You have no workout plan yet."
DAY_NOT_FOUND = "Workout day not found."
SESSION_NOT_FOUND = "Completed workout not found."
ALREADY_DONE = "You already marked this workout as done on that date."
EXERCISE_NOT_FOUND = "Exercise not found."
DEFAULT_DAYS = 3
MAX_SESSIONS = 10_000
MAX_SESSION_RANGE_DAYS = 400

GENERAL_CAUTION = (
    "This is a general training plan, not medical or rehabilitation advice. Warm up first, "
    "use a weight you can control with good form, and stop any exercise that hurts."
)
MEDICAL_CAUTION = (
    "You told us you have a medical condition. Ask your doctor which exercises suit you "
    "before you start."
)
PREGNANCY_CAUTION = (
    "During pregnancy and after giving birth, check with your doctor or midwife before "
    "starting or changing exercise."
)
UNDER_18_CAUTION = (
    "Under 18: learn each movement with light weights, ideally with a coach, teacher or "
    "parent watching."
)
BEGINNER_CAP_NOTE = (
    "Exercises are kept to beginner level because of the health details in your profile."
)
UNDER_18_CAP_NOTE = "Advanced lifts are left out because you are under 18."


# --- The exercise library ----------------------------------------------------------------


def exercise_info(exercise: Exercise) -> ExerciseInfo:
    return ExerciseInfo(
        id=exercise.id,
        name=exercise.name,
        primary=exercise.primary_muscle,
        pattern=exercise.movement_pattern,
        difficulty=exercise.difficulty,
        equipment=exercise.equipment,
        needs=frozenset(row.equipment for row in exercise.needs),
        compound=exercise.is_compound,
        timed=exercise.is_timed,
        unilateral=exercise.is_unilateral,
        regression=exercise.is_regression,
    )


def exercise_response(exercise: Exercise) -> ExerciseResponse:
    return ExerciseResponse(
        id=exercise.id,
        slug=exercise.slug,
        name=exercise.name,
        primary_muscle=exercise.primary_muscle,
        secondary_muscles=exercise.secondary_muscles,
        equipment=exercise.equipment,
        needs=sorted(row.equipment for row in exercise.needs),
        movement_pattern=exercise.movement_pattern,
        difficulty=exercise.difficulty,
        is_compound=exercise.is_compound,
        is_timed=exercise.is_timed,
        is_unilateral=exercise.is_unilateral,
        steps=[step for step in exercise.instructions.splitlines() if step.strip()],
        tips=exercise.tips,
    )


def _active_exercises(db: Session) -> list[Exercise]:
    return list(
        db.scalars(
            select(Exercise)
            .where(Exercise.is_active.is_(True))
            .options(selectinload(Exercise.needs))
            .order_by(Exercise.name)
        )
    )


def list_exercises(
    db: Session,
    *,
    muscle: MuscleGroup | None = None,
    equipment: list[Equipment] | None = None,
    difficulty: ExperienceLevel | None = None,
    q: str | None = None,
) -> list[Exercise]:
    """The library. With `equipment`, only exercises that need nothing else."""
    have = set(equipment or []) | {Equipment.BODYWEIGHT}
    term = (q or "").strip().lower()
    return [
        exercise
        for exercise in _active_exercises(db)
        if (muscle is None or exercise.primary_muscle is muscle)
        and (difficulty is None or exercise.difficulty is difficulty)
        and (equipment is None or {row.equipment for row in exercise.needs} <= have)
        and (not term or term in exercise.name.lower())
    ]


def get_exercise(db: Session, exercise_id: int) -> Exercise:
    exercise = db.scalar(
        select(Exercise)
        .where(Exercise.id == exercise_id, Exercise.is_active.is_(True))
        .options(selectinload(Exercise.needs))
    )
    if exercise is None:
        raise NotFoundError(EXERCISE_NOT_FOUND)
    return exercise


# --- Plans -------------------------------------------------------------------------------


def _plan_query():
    return select(WorkoutPlan).options(
        selectinload(WorkoutPlan.days)
        .selectinload(WorkoutPlanDay.exercises)
        .selectinload(WorkoutPlanExercise.exercise)
        .selectinload(Exercise.needs)
    )


def active_plan(db: Session, user: User) -> WorkoutPlan:
    plan = db.scalar(
        _plan_query().where(WorkoutPlan.user_id == user.id, WorkoutPlan.is_active.is_(True))
    )
    if plan is None:
        raise NotFoundError(NO_PLAN)
    return plan


def _difficulty_cap(user: User) -> tuple[ExperienceLevel | None, str | None]:
    profile = user.profile
    if profile is None:
        return None, None
    if profile.has_medical_condition or profile.is_pregnant_or_breastfeeding:
        return ExperienceLevel.BEGINNER, BEGINNER_CAP_NOTE
    if profile.age < 18 and profile.workout_experience is ExperienceLevel.ADVANCED:
        return ExperienceLevel.INTERMEDIATE, UNDER_18_CAP_NOTE
    return None, None


def generate_plan(db: Session, user: User, body: GenerateWorkoutRequest) -> WorkoutPlan:
    profile = user.profile
    if profile is None:
        raise NotFoundError(body_analysis_service.NO_PROFILE)
    days = body.days_per_week or min(max(profile.workout_days_per_week, 0), 6) or DEFAULT_DAYS
    cap, cap_note = _difficulty_cap(user)
    request = WorkoutRequest(
        goal=profile.fitness_goal,
        experience=profile.workout_experience,
        days_per_week=days,
        session_minutes=body.session_duration_min,
        equipment=frozenset(body.equipment),
        split=None if body.split == "recommended" else SplitType(body.split),
        max_difficulty=cap,
    )
    exercises = {exercise.id: exercise for exercise in _active_exercises(db)}
    try:
        draft = build_plan(request, [exercise_info(e) for e in exercises.values()])
    except InvalidWorkoutRequestError as exc:
        raise DomainValidationError(
            str(exc), details=[{"field": "body.split", "message": str(exc)}]
        ) from exc

    # A new plan replaces the old one; completed workouts keep their titles (SET NULL).
    for old in db.scalars(select(WorkoutPlan).where(WorkoutPlan.user_id == user.id)):
        db.delete(old)
    db.flush()

    plan = WorkoutPlan(
        user_id=user.id,
        name=draft.name,
        split_type=draft.split,
        fitness_goal=request.goal,
        experience=request.experience,
        days_per_week=days,
        session_duration_min=body.session_duration_min,
        equipment=sorted(piece.value for piece in body.equipment),
        notes=[*([cap_note] if cap_note else []), *draft.notes],
        is_active=True,
        days=[
            WorkoutPlanDay(
                day_number=day.day_number,
                title=day.title,
                focus=day.focus,
                exercises=[
                    WorkoutPlanExercise(
                        exercise=exercises[item.exercise_id],
                        position=position,
                        sets=item.prescription.sets,
                        reps_min=item.prescription.reps_min,
                        reps_max=item.prescription.reps_max,
                        rest_seconds=item.prescription.rest_seconds,
                        notes=item.note,
                    )
                    for position, item in enumerate(day.exercises)
                ],
            )
            for day in draft.days
        ],
    )
    db.add(plan)
    db.commit()
    db.expire_all()
    return active_plan(db, user)


def cautions(user: User) -> list[str]:
    notes = [GENERAL_CAUTION]
    profile = user.profile
    if profile is None:
        return notes
    if profile.has_medical_condition:
        notes.append(MEDICAL_CAUTION)
    if profile.is_pregnant_or_breastfeeding:
        notes.append(PREGNANCY_CAUTION)
    if profile.age < 18:
        notes.append(UNDER_18_CAUTION)
    return notes


def _planned(row: WorkoutPlanExercise) -> PlannedExerciseResponse:
    return PlannedExerciseResponse(
        id=row.id,
        position=row.position,
        exercise=exercise_response(row.exercise),
        sets=row.sets,
        reps_min=row.reps_min,
        reps_max=row.reps_max,
        unit="seconds" if row.exercise.is_timed else "reps",
        rest_seconds=row.rest_seconds,
        notes=row.notes,
    )


def to_response(plan: WorkoutPlan, user: User) -> WorkoutPlanResponse:
    weekdays = WEEKDAYS.get(plan.days_per_week, tuple(range(7)))
    days = []
    for index, day in enumerate(plan.days):
        chosen = [
            (
                exercise_info(row.exercise),
                Prescription(row.sets, row.reps_min, row.reps_max, row.rest_seconds),
            )
            for row in day.exercises
        ]
        days.append(
            WorkoutDayResponse(
                id=day.id,
                day_number=day.day_number,
                title=day.title,
                focus=day.focus,
                suggested_weekday=weekdays[index % len(weekdays)],
                estimated_minutes=session_minutes(chosen, plan.session_duration_min),
                exercises=[_planned(row) for row in day.exercises],
            )
        )
    profile = user.profile
    changed = profile is not None and (
        profile.fitness_goal is not plan.fitness_goal
        or profile.workout_experience is not plan.experience
    )
    return WorkoutPlanResponse(
        id=plan.id,
        name=plan.name,
        split_type=plan.split_type,
        fitness_goal=plan.fitness_goal,
        experience=plan.experience,
        days_per_week=plan.days_per_week,
        session_duration_min=plan.session_duration_min,
        equipment=[Equipment(piece) for piece in plan.equipment],
        notes=list(plan.notes or []),
        cautions=cautions(user),
        profile_changed=changed,
        created_at=plan.created_at,
        days=days,
    )


# --- Completed workouts ------------------------------------------------------------------


def complete(db: Session, user: User, body: CompleteWorkoutRequest) -> WorkoutSession:
    day = db.scalar(
        select(WorkoutPlanDay)
        .join(WorkoutPlan)
        .where(WorkoutPlanDay.id == body.plan_day_id, WorkoutPlan.user_id == user.id)
    )
    if day is None:
        raise NotFoundError(DAY_NOT_FOUND)
    done = db.scalar(
        select(WorkoutSession.id).where(
            WorkoutSession.user_id == user.id,
            WorkoutSession.plan_day_id == day.id,
            WorkoutSession.session_date == body.session_date,
        )
    )
    if done is not None:
        raise ConflictError(ALREADY_DONE)
    count = db.scalar(
        select(func.count()).select_from(WorkoutSession).where(WorkoutSession.user_id == user.id)
    )
    if (count or 0) >= MAX_SESSIONS:
        raise ConflictError(f"You can keep up to {MAX_SESSIONS:,} completed workouts.")
    session = WorkoutSession(
        user_id=user.id,
        workout_plan_id=day.workout_plan_id,
        plan_day_id=day.id,
        session_date=body.session_date,
        title=day.title[:120],
        duration_min=body.duration_min,
        notes=body.notes,
    )
    db.add(session)
    try:
        db.commit()
    except IntegrityError as exc:  # the same request twice at once
        db.rollback()
        raise ConflictError(ALREADY_DONE) from exc
    db.refresh(session)
    return session


def sessions(db: Session, user: User, start: date, end: date) -> list[WorkoutSession]:
    if end < start:
        raise DomainValidationError(
            "The end date is before the start date.",
            details=[{"field": "query.end", "message": "Use a date on or after the start"}],
        )
    if (end - start).days + 1 > MAX_SESSION_RANGE_DAYS:
        raise DomainValidationError(
            f"Ask for at most {MAX_SESSION_RANGE_DAYS} days at a time.",
            details=[{"field": "query.end", "message": f"At most {MAX_SESSION_RANGE_DAYS} days"}],
        )
    return list(
        db.scalars(
            select(WorkoutSession)
            .where(
                WorkoutSession.user_id == user.id,
                WorkoutSession.session_date >= start,
                WorkoutSession.session_date <= end,
            )
            .order_by(WorkoutSession.session_date.desc(), WorkoutSession.id.desc())
        )
    )


def session_response(session: WorkoutSession) -> WorkoutSessionResponse:
    return WorkoutSessionResponse.model_validate(session, from_attributes=True)


def delete_session(db: Session, user: User, session_id: int) -> None:
    session = db.scalar(
        select(WorkoutSession).where(
            WorkoutSession.id == session_id, WorkoutSession.user_id == user.id
        )
    )
    if session is None:
        raise NotFoundError(SESSION_NOT_FOUND)
    db.delete(session)
    db.commit()
