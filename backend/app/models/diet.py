"""Generated daily diet plans: plan -> meals (one per slot) -> food items with grams.

Nutrition and cost are computed from the referenced foods when a plan is read, so plans
always reflect the user's current price overrides. The targets used at generation time
are stored on the plan, so later profile edits do not rewrite its history.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    false,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import DietPreference, FitnessGoal, MealType, PlanStatus
from app.database.base import Base
from app.models.mixins import TimestampMixin, enum_column

if TYPE_CHECKING:
    from app.models.food import FoodItem


class DietPlan(TimestampMixin, Base):
    __tablename__ = "diet_plans"
    __table_args__ = (
        Index("ix_diet_plans_user_created", "user_id", "created_at"),
        # At most one active plan per user (used by the dashboard and grocery planner).
        Index(
            "uq_diet_plans_one_active_per_user",
            "user_id",
            unique=True,
            postgresql_where=text("is_active"),
            sqlite_where=text("is_active"),
        ),
        CheckConstraint(
            "target_kcal > 0 AND target_protein_g >= 0 AND target_carbs_g >= 0 "
            "AND target_fat_g >= 0",
            name="targets_valid",
        ),
        CheckConstraint("daily_budget_inr > 0", name="budget_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(120))
    status: Mapped[PlanStatus] = enum_column(
        PlanStatus, "status", default=PlanStatus.DRAFT, server_default=PlanStatus.DRAFT.value
    )
    is_active: Mapped[bool] = mapped_column(default=False, server_default=false())

    # Snapshot of the inputs the plan was generated for.
    target_kcal: Mapped[float] = mapped_column(Numeric(6, 1, asdecimal=False))
    target_protein_g: Mapped[float] = mapped_column(Numeric(5, 1, asdecimal=False))
    target_carbs_g: Mapped[float] = mapped_column(Numeric(5, 1, asdecimal=False))
    target_fat_g: Mapped[float] = mapped_column(Numeric(5, 1, asdecimal=False))
    target_fibre_g: Mapped[float] = mapped_column(
        Numeric(5, 1, asdecimal=False), default=0, server_default=text("0")
    )
    daily_budget_inr: Mapped[float] = mapped_column(Numeric(8, 2, asdecimal=False))
    diet_preference: Mapped[DietPreference] = enum_column(DietPreference, "diet_preference")
    fitness_goal: Mapped[FitnessGoal] = enum_column(FitnessGoal, "fitness_goal")
    # Random seed used by the generator, so a plan can be reproduced exactly.
    generation_seed: Mapped[int | None]

    meals: Mapped[list[DietMeal]] = relationship(
        back_populates="plan",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="DietMeal.position",
    )


class DietMeal(Base):
    __tablename__ = "diet_meals"
    __table_args__ = (UniqueConstraint("diet_plan_id", "meal_type"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    diet_plan_id: Mapped[int] = mapped_column(ForeignKey("diet_plans.id", ondelete="CASCADE"))
    meal_type: Mapped[MealType] = enum_column(MealType, "meal_type")
    name: Mapped[str] = mapped_column(String(150))
    # The meal template it was built from (app/data/meals/templates.py); NULL if none.
    template_key: Mapped[str | None] = mapped_column(String(60))
    # This slot's share of the daily calorie target.
    target_kcal: Mapped[float] = mapped_column(Numeric(6, 1, asdecimal=False))
    position: Mapped[int] = mapped_column(default=0, server_default=text("0"))

    plan: Mapped[DietPlan] = relationship(back_populates="meals")
    items: Mapped[list[DietMealItem]] = relationship(
        back_populates="meal",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="DietMealItem.position",
    )


class DietMealItem(Base):
    __tablename__ = "diet_meal_items"
    __table_args__ = (
        CheckConstraint("quantity_g > 0 AND quantity_g <= 2000", name="quantity_range"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    diet_meal_id: Mapped[int] = mapped_column(
        ForeignKey("diet_meals.id", ondelete="CASCADE"), index=True
    )
    food_item_id: Mapped[int] = mapped_column(ForeignKey("food_items.id"), index=True)
    quantity_g: Mapped[float] = mapped_column(Numeric(7, 1, asdecimal=False))
    position: Mapped[int] = mapped_column(default=0, server_default=text("0"))

    meal: Mapped[DietMeal] = relationship(back_populates="items")
    food_item: Mapped[FoodItem] = relationship()
