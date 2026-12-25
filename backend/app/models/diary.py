"""Daily food diary."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Index, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.enums import MealType
from app.models.mixins import TimestampMixin, enum_column

if TYPE_CHECKING:
    from app.models.food import FoodItem


class FoodDiaryEntry(TimestampMixin, Base):
    """One logged food.

    Nutrient columns are a snapshot taken when the entry is saved: editing a custom food
    later must not change what the user recorded as eaten on a past date.
    `entry_date` is the user's local calendar date, sent by the client.
    """

    __tablename__ = "food_diary"
    __table_args__ = (
        Index("ix_food_diary_user_date", "user_id", "entry_date"),
        CheckConstraint("quantity_g > 0 AND quantity_g <= 5000", name="quantity_range"),
        CheckConstraint(
            "kcal >= 0 AND protein_g >= 0 AND carbs_g >= 0 AND fat_g >= 0 AND fibre_g >= 0",
            name="nutrients_non_negative",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    entry_date: Mapped[date]
    meal_type: Mapped[MealType] = enum_column(MealType, "meal_type")
    food_item_id: Mapped[int] = mapped_column(ForeignKey("food_items.id"), index=True)
    quantity_g: Mapped[float] = mapped_column(Numeric(7, 1, asdecimal=False))

    kcal: Mapped[float] = mapped_column(Numeric(7, 1, asdecimal=False))
    protein_g: Mapped[float] = mapped_column(Numeric(6, 2, asdecimal=False))
    carbs_g: Mapped[float] = mapped_column(Numeric(6, 2, asdecimal=False))
    fat_g: Mapped[float] = mapped_column(Numeric(6, 2, asdecimal=False))
    fibre_g: Mapped[float] = mapped_column(Numeric(6, 2, asdecimal=False))

    food_item: Mapped[FoodItem] = relationship()
