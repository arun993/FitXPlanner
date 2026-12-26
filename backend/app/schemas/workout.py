"""Request and response bodies for /workouts (plans, the exercise library, completed workouts)."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.enums import (
    Equipment,
    ExperienceLevel,
    FitnessGoal,
    MovementPattern,
    MuscleGroup,
    SplitType,
)
from app.schemas.common import LocalDate


class ExerciseResponse(BaseModel):
    id: int
    slug: str
    name: str
    primary_muscle: MuscleGroup
    secondary_muscles: str | None
    equipment: Equipment = Field(description="The main piece, for grouping")
    needs: list[Equipment] = Field(description="Everything it needs; empty for bodyweight")
    movement_pattern: MovementPattern
    difficulty: ExperienceLevel
    is_compound: bool
    is_timed: bool = Field(description="Held for a time: the plan's reps are seconds")
    is_unilateral: bool = Field(description="Reps are for each side")
    steps: list[str]
    tips: str | None


class ExerciseList(BaseModel):
    items: list[ExerciseResponse]
    total: int


class GenerateWorkoutRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    split: SplitType | Literal["recommended"] = Field(
        default="recommended",
        description="Recommended: beginner full body or upper/lower for beginners, then full "
        "body (1-3 days), upper/lower (4) or push/pull/legs (5-6)",
    )
    days_per_week: int | None = Field(
        default=None, ge=1, le=6, description="Leave it out to use your profile's workout days"
    )
    session_duration_min: int = Field(default=45, ge=15, le=180)
    equipment: list[Equipment] = Field(
        default_factory=list,
        max_length=len(Equipment),
        description="What you have; bodyweight exercises are always included",
    )

    @field_validator("equipment")
    @classmethod
    def _deduplicate(cls, values: list[Equipment]) -> list[Equipment]:
        return [piece for piece in dict.fromkeys(values) if piece is not Equipment.BODYWEIGHT]


class PlannedExerciseResponse(BaseModel):
    id: int
    position: int
    exercise: ExerciseResponse
    sets: int
    reps_min: int
    reps_max: int
    unit: Literal["reps", "seconds"]
    rest_seconds: int
    notes: str | None


class WorkoutDayResponse(BaseModel):
    id: int
    day_number: int
    title: str
    focus: str
    suggested_weekday: int = Field(ge=0, le=6, description="0 is Monday")
    estimated_minutes: int
    exercises: list[PlannedExerciseResponse]


class WorkoutPlanResponse(BaseModel):
    id: int
    name: str
    split_type: SplitType
    fitness_goal: FitnessGoal
    experience: ExperienceLevel
    days_per_week: int
    session_duration_min: int
    equipment: list[Equipment]
    notes: list[str] = Field(description="What the plan could not include, and why")
    cautions: list[str] = Field(
        description="Safety notes for you; always includes that this is not medical advice"
    )
    profile_changed: bool = Field(
        description="True when your goal or experience changed since the plan was made"
    )
    created_at: datetime
    days: list[WorkoutDayResponse]


class CompleteWorkoutRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    plan_day_id: int = Field(ge=1)
    session_date: LocalDate
    duration_min: int | None = Field(default=None, ge=1, le=600)
    notes: str | None = Field(default=None, max_length=500)

    @field_validator("notes")
    @classmethod
    def _blank_is_none(cls, value: str | None) -> str | None:
        return (value or "").strip() or None


class WorkoutSessionResponse(BaseModel):
    id: int
    workout_plan_id: int | None = Field(description="None once the plan is replaced")
    plan_day_id: int | None
    session_date: date
    title: str = Field(description="The day's title when it was done")
    duration_min: int | None
    notes: str | None
    completed_at: datetime


class WorkoutSessionList(BaseModel):
    items: list[WorkoutSessionResponse] = Field(description="Newest first")
    total: int
