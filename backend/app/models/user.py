"""Users, onboarding profiles and per-user dietary restrictions."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Numeric, String, false, text, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import (
    ActivityLevel,
    Allergen,
    DailyActivity,
    DietPreference,
    ExperienceLevel,
    FitnessGoal,
    FoodPreferenceKind,
    Gender,
)
from app.database.base import Base
from app.models.mixins import TimestampMixin, enum_column

if TYPE_CHECKING:
    from app.models.food import FoodItem


class User(TimestampMixin, Base):
    __tablename__ = "users"
    __table_args__ = (
        # Emails are normalised to lower case by the service layer; the DB enforces it.
        CheckConstraint("email = lower(email)", name="email_lowercase"),
        # Registered accounts sign in with email + password; guest accounts have neither
        # (their long-lived access token is the only key) until they are upgraded.
        CheckConstraint(
            "(is_guest AND email IS NULL AND password_hash IS NULL) "
            "OR (NOT is_guest AND email IS NOT NULL AND password_hash IS NOT NULL)",
            name="guest_credentials",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str | None] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str | None] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(100))
    is_guest: Mapped[bool] = mapped_column(default=False, server_default=false())
    is_active: Mapped[bool] = mapped_column(default=True, server_default=true())
    # Incremented on password change / "log out everywhere"; JWTs carry it as the `ver` claim.
    token_version: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    profile: Mapped[UserProfile | None] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    allergies: Mapped[list[UserAllergy]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    food_preferences: Mapped[list[UserFoodPreference]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )

    def __repr__(self) -> str:
        return f"User(id={self.id!r}, email={self.email!r})"


class UserProfile(TimestampMixin, Base):
    """Onboarding data. One row per user (1:1, shares the user's primary key)."""

    __tablename__ = "user_profiles"
    __table_args__ = (
        CheckConstraint("age BETWEEN 13 AND 100", name="age_range"),
        CheckConstraint("height_cm BETWEEN 100 AND 250", name="height_range"),
        CheckConstraint("current_weight_kg BETWEEN 25 AND 300", name="current_weight_range"),
        CheckConstraint("target_weight_kg BETWEEN 25 AND 300", name="target_weight_range"),
        CheckConstraint(
            "body_fat_pct IS NULL OR body_fat_pct BETWEEN 3 AND 70", name="body_fat_range"
        ),
        CheckConstraint("workout_days_per_week BETWEEN 0 AND 7", name="workout_days_range"),
        CheckConstraint("daily_budget_inr > 0", name="budget_positive"),
        CheckConstraint("meals_per_day BETWEEN 3 AND 5", name="meals_per_day_range"),
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )

    # Physical
    age: Mapped[int]
    gender: Mapped[Gender] = enum_column(Gender, "gender")
    height_cm: Mapped[float] = mapped_column(Numeric(5, 1, asdecimal=False))
    current_weight_kg: Mapped[float] = mapped_column(Numeric(5, 2, asdecimal=False))
    target_weight_kg: Mapped[float] = mapped_column(Numeric(5, 2, asdecimal=False))
    body_fat_pct: Mapped[float | None] = mapped_column(Numeric(4, 1, asdecimal=False))

    # Lifestyle
    activity_level: Mapped[ActivityLevel] = enum_column(ActivityLevel, "activity_level")
    daily_activity: Mapped[DailyActivity] = enum_column(DailyActivity, "daily_activity")
    workout_days_per_week: Mapped[int]
    workout_experience: Mapped[ExperienceLevel] = enum_column(ExperienceLevel, "workout_experience")

    # Goal and diet
    fitness_goal: Mapped[FitnessGoal] = enum_column(FitnessGoal, "fitness_goal")
    diet_preference: Mapped[DietPreference] = enum_column(DietPreference, "diet_preference")
    daily_budget_inr: Mapped[float] = mapped_column(Numeric(8, 2, asdecimal=False))
    meals_per_day: Mapped[int]

    # Safety flags: switch targets to conservative mode. No diagnosis details are stored.
    is_pregnant_or_breastfeeding: Mapped[bool] = mapped_column(
        default=False, server_default=false()
    )
    has_medical_condition: Mapped[bool] = mapped_column(default=False, server_default=false())

    user: Mapped[User] = relationship(back_populates="profile")


class UserAllergy(Base):
    __tablename__ = "user_allergies"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    allergen: Mapped[Allergen] = enum_column(Allergen, "allergen", primary_key=True)

    user: Mapped[User] = relationship(back_populates="allergies")


class UserFoodPreference(Base):
    """Foods the user prefers (boosted by the planner) or dislikes (excluded)."""

    __tablename__ = "user_food_preferences"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    food_item_id: Mapped[int] = mapped_column(
        ForeignKey("food_items.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    preference: Mapped[FoodPreferenceKind] = enum_column(FoodPreferenceKind, "preference")

    user: Mapped[User] = relationship(back_populates="food_preferences")
    food_item: Mapped[FoodItem] = relationship()
