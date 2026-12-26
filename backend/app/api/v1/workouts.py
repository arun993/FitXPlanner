"""Workout plans, the exercise library and completed workouts.

Plans are general training guidance, not medical or rehabilitation advice. Every query is
scoped to the signed-in user; another user's plan day or workout is reported as not found.
"""

from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, Query, Response, status

from app.api.deps import CurrentUserDep, DbSession, RateLimiterDep
from app.core.enums import Equipment, ExperienceLevel, MuscleGroup
from app.core.exceptions import RateLimitError
from app.core.rate_limit import Limit
from app.schemas.common import ErrorResponse
from app.schemas.workout import (
    CompleteWorkoutRequest,
    ExerciseList,
    ExerciseResponse,
    GenerateWorkoutRequest,
    WorkoutPlanResponse,
    WorkoutSessionList,
    WorkoutSessionResponse,
)
from app.services import workout_service

router = APIRouter(prefix="/workouts", tags=["workouts"])

GENERATIONS_PER_USER = Limit(max_events=30, window_seconds=10 * 60)

_GENERATE_DESCRIPTION = (
    "Builds a weekly training plan from your profile's goal and experience and the days, "
    "session length, equipment and split you choose. Each day fills movement slots (squat, "
    "hinge, push, pull, core, then smaller muscles) with exercises you can do with your "
    "equipment, with sets, reps and rest for your goal, as many as fit the session length. "
    "The new plan replaces your current one; completed workouts are kept."
)


@router.get("/exercises", summary="The exercise library")
def list_exercises(
    db: DbSession,
    _: CurrentUserDep,
    muscle: Annotated[MuscleGroup | None, Query(description="Main muscle")] = None,
    equipment: Annotated[
        list[Equipment] | None,
        Query(description="Equipment you have: only exercises that need nothing else"),
    ] = None,
    difficulty: ExperienceLevel | None = None,
    q: Annotated[str | None, Query(max_length=60, description="Part of the name")] = None,
) -> ExerciseList:
    exercises = workout_service.list_exercises(
        db, muscle=muscle, equipment=equipment, difficulty=difficulty, q=q
    )
    return ExerciseList(
        items=[workout_service.exercise_response(e) for e in exercises], total=len(exercises)
    )


@router.get(
    "/exercises/{exercise_id}",
    summary="One exercise",
    responses={404: {"model": ErrorResponse, "description": "No such exercise"}},
)
def read_exercise(exercise_id: int, db: DbSession, _: CurrentUserDep) -> ExerciseResponse:
    return workout_service.exercise_response(workout_service.get_exercise(db, exercise_id))


@router.post(
    "/generate",
    status_code=status.HTTP_201_CREATED,
    summary="Make a new workout plan",
    description=_GENERATE_DESCRIPTION,
    responses={
        404: {"model": ErrorResponse, "description": "Onboarding not finished yet"},
        422: {"model": ErrorResponse, "description": "The split does not suit the days"},
        429: {"model": ErrorResponse, "description": "Too many plans made; see Retry-After"},
    },
)
def generate_plan(
    user: CurrentUserDep,
    db: DbSession,
    limiter: RateLimiterDep,
    body: GenerateWorkoutRequest | None = None,
) -> WorkoutPlanResponse:
    key = f"workout-generate:{user.id}"
    wait = limiter.retry_after(key, GENERATIONS_PER_USER)
    if wait:
        raise RateLimitError(
            "You have made many plans in a short time. Try again in a few minutes.",
            retry_after_seconds=wait,
        )
    limiter.hit(key, GENERATIONS_PER_USER)
    plan = workout_service.generate_plan(db, user, body or GenerateWorkoutRequest())
    return workout_service.to_response(plan, user)


@router.get(
    "",
    summary="Your workout plan",
    responses={404: {"model": ErrorResponse, "description": "No plan yet"}},
)
def read_plan(user: CurrentUserDep, db: DbSession) -> WorkoutPlanResponse:
    return workout_service.to_response(workout_service.active_plan(db, user), user)


_DAY_ERRORS: dict[int | str, dict[str, Any]] = {
    404: {"model": ErrorResponse, "description": "No such day in your plan"},
    409: {"model": ErrorResponse, "description": "Already marked as done on that date"},
}


@router.post(
    "/complete",
    status_code=status.HTTP_201_CREATED,
    summary="Mark a day of your plan as done on a date",
    responses=_DAY_ERRORS,
)
def complete_workout(
    body: CompleteWorkoutRequest, user: CurrentUserDep, db: DbSession
) -> WorkoutSessionResponse:
    return workout_service.session_response(workout_service.complete(db, user, body))


@router.get(
    "/sessions",
    summary="Your completed workouts between two dates (at most 400 days)",
    responses={422: {"model": ErrorResponse, "description": "The range is wrong or too long"}},
)
def list_sessions(
    user: CurrentUserDep,
    db: DbSession,
    start: Annotated[date, Query(description="Your local date")],
    end: Annotated[date, Query(description="Your local date")],
) -> WorkoutSessionList:
    rows = workout_service.sessions(db, user, start, end)
    return WorkoutSessionList(
        items=[workout_service.session_response(row) for row in rows], total=len(rows)
    )


@router.delete(
    "/sessions/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Undo a completed workout",
    responses={404: {"model": ErrorResponse, "description": "No such workout among yours"}},
)
def delete_session(session_id: int, user: CurrentUserDep, db: DbSession) -> Response:
    workout_service.delete_session(db, user, session_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
