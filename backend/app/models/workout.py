"""Exercise library, generated workout plans and completed sessions.

workout_plans 1─* workout_plan_days 1─* workout_plan_exercises *─1 exercises
exercises 1─* exercise_equipment (everything an exercise needs, e.g. dumbbells and a bench)
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    false,
    func,
    text,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import (
    Equipment,
    ExperienceLevel,
    FitnessGoal,
    MovementPattern,
    MuscleGroup,
    SplitType,
)
from app.database.base import Base, PortableJSON
from app.models.mixins import TimestampMixin, enum_column


class Exercise(Base):
    __tablename__ = "exercises"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    primary_muscle: Mapped[MuscleGroup] = enum_column(MuscleGroup, "primary_muscle", index=True)
    secondary_muscles: Mapped[str | None] = mapped_column(String(200))  # display text only
    # The main piece, for grouping the library; `needs` lists everything required.
    equipment: Mapped[Equipment] = enum_column(Equipment, "equipment")
    movement_pattern: Mapped[MovementPattern] = enum_column(MovementPattern, "movement_pattern")
    difficulty: Mapped[ExperienceLevel] = enum_column(ExperienceLevel, "difficulty")
    is_compound: Mapped[bool] = mapped_column(default=False, server_default=false())
    # Timed holds (e.g. plank): the plan's reps columns are seconds.
    is_timed: Mapped[bool] = mapped_column(default=False, server_default=false())
    # Reps are for each side (one-arm rows, lunges).
    is_unilateral: Mapped[bool] = mapped_column(default=False, server_default=false())
    # An easier version for building up to another exercise (knee push-up).
    is_regression: Mapped[bool] = mapped_column(default=False, server_default=false())
    instructions: Mapped[str] = mapped_column(Text)  # one step per line
    tips: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(default=True, server_default=true())

    needs: Mapped[list[ExerciseEquipment]] = relationship(
        back_populates="exercise", cascade="all, delete-orphan", passive_deletes=True
    )


class ExerciseEquipment(Base):
    """One piece of equipment an exercise needs. Bodyweight exercises need none."""

    __tablename__ = "exercise_equipment"

    exercise_id: Mapped[int] = mapped_column(
        ForeignKey("exercises.id", ondelete="CASCADE"), primary_key=True
    )
    equipment: Mapped[Equipment] = enum_column(Equipment, "equipment", primary_key=True)

    exercise: Mapped[Exercise] = relationship(back_populates="needs")


class WorkoutPlan(TimestampMixin, Base):
    __tablename__ = "workout_plans"
    __table_args__ = (
        Index(
            "uq_workout_plans_one_active_per_user",
            "user_id",
            unique=True,
            postgresql_where=text("is_active"),
            sqlite_where=text("is_active"),
        ),
        CheckConstraint("days_per_week BETWEEN 1 AND 7", name="days_per_week_range"),
        CheckConstraint("session_duration_min BETWEEN 15 AND 180", name="duration_range"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    split_type: Mapped[SplitType] = enum_column(SplitType, "split_type")
    fitness_goal: Mapped[FitnessGoal] = enum_column(FitnessGoal, "fitness_goal")
    experience: Mapped[ExperienceLevel] = enum_column(ExperienceLevel, "experience")
    days_per_week: Mapped[int]
    session_duration_min: Mapped[int]
    # Snapshot of the equipment the plan was generated for (never queried relationally).
    equipment: Mapped[list[str]] = mapped_column(PortableJSON, default=list)
    # What the generator could not do, e.g. no pulling exercise for the equipment (a snapshot).
    notes: Mapped[list[str]] = mapped_column(PortableJSON, default=list, server_default="[]")
    is_active: Mapped[bool] = mapped_column(default=False, server_default=false())

    days: Mapped[list[WorkoutPlanDay]] = relationship(
        back_populates="plan",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="WorkoutPlanDay.day_number",
    )


class WorkoutPlanDay(Base):
    __tablename__ = "workout_plan_days"
    __table_args__ = (
        UniqueConstraint("workout_plan_id", "day_number"),
        CheckConstraint("day_number BETWEEN 1 AND 7", name="day_number_range"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    workout_plan_id: Mapped[int] = mapped_column(ForeignKey("workout_plans.id", ondelete="CASCADE"))
    day_number: Mapped[int]
    title: Mapped[str] = mapped_column(String(100))  # e.g. "Push: chest, shoulders, triceps"
    focus: Mapped[str] = mapped_column(String(60))  # e.g. "push"

    plan: Mapped[WorkoutPlan] = relationship(back_populates="days")
    exercises: Mapped[list[WorkoutPlanExercise]] = relationship(
        back_populates="day",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="WorkoutPlanExercise.position",
    )


class WorkoutPlanExercise(Base):
    __tablename__ = "workout_plan_exercises"
    __table_args__ = (
        CheckConstraint("sets BETWEEN 1 AND 10", name="sets_range"),
        CheckConstraint(
            "reps_min >= 1 AND reps_max >= reps_min AND reps_max <= 300", name="reps_range"
        ),
        CheckConstraint("rest_seconds BETWEEN 0 AND 600", name="rest_range"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    plan_day_id: Mapped[int] = mapped_column(
        ForeignKey("workout_plan_days.id", ondelete="CASCADE"), index=True
    )
    exercise_id: Mapped[int] = mapped_column(ForeignKey("exercises.id"), index=True)
    position: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    sets: Mapped[int]
    reps_min: Mapped[int]
    reps_max: Mapped[int]
    rest_seconds: Mapped[int]
    notes: Mapped[str | None] = mapped_column(String(255))

    day: Mapped[WorkoutPlanDay] = relationship(back_populates="exercises")
    exercise: Mapped[Exercise] = relationship()


class WorkoutSession(TimestampMixin, Base):
    """A completed workout. Kept (with a title snapshot) even if its plan is deleted."""

    __tablename__ = "workout_sessions"
    __table_args__ = (
        Index("ix_workout_sessions_user_date", "user_id", "session_date"),
        UniqueConstraint("user_id", "plan_day_id", "session_date"),
        CheckConstraint(
            "duration_min IS NULL OR duration_min BETWEEN 1 AND 600", name="duration_range"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    workout_plan_id: Mapped[int | None] = mapped_column(
        ForeignKey("workout_plans.id", ondelete="SET NULL"), index=True
    )
    plan_day_id: Mapped[int | None] = mapped_column(
        ForeignKey("workout_plan_days.id", ondelete="SET NULL"), index=True
    )
    session_date: Mapped[date]
    title: Mapped[str] = mapped_column(String(120))
    duration_min: Mapped[int | None]
    notes: Mapped[str | None] = mapped_column(String(500))
    completed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
