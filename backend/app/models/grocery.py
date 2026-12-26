"""Weekly grocery lists generated from a diet plan, plus user-added items."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Index, Numeric, String, false, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import GroceryUnit
from app.database.base import Base
from app.models.mixins import TimestampMixin, enum_column

if TYPE_CHECKING:
    from app.models.diet import DietPlan
    from app.models.food import FoodCategory, FoodItem


class GroceryList(TimestampMixin, Base):
    __tablename__ = "grocery_lists"
    __table_args__ = (
        Index("ix_grocery_lists_user_week", "user_id", "week_start"),
        CheckConstraint("weekly_budget_inr >= 0", name="budget_non_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    # The plan the list was generated from; the list survives if the plan is deleted.
    diet_plan_id: Mapped[int | None] = mapped_column(
        ForeignKey("diet_plans.id", ondelete="SET NULL"), index=True
    )
    name: Mapped[str] = mapped_column(String(120))
    week_start: Mapped[date]
    weekly_budget_inr: Mapped[float] = mapped_column(Numeric(10, 2, asdecimal=False))

    diet_plan: Mapped[DietPlan | None] = relationship()
    items: Mapped[list[GroceryItem]] = relationship(
        back_populates="grocery_list",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="GroceryItem.position",
    )


class GroceryItem(TimestampMixin, Base):
    __tablename__ = "grocery_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint(
            "estimated_cost_inr IS NULL OR estimated_cost_inr >= 0", name="cost_non_negative"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    grocery_list_id: Mapped[int] = mapped_column(
        ForeignKey("grocery_lists.id", ondelete="CASCADE"), index=True
    )
    # NULL for items the user typed in that are not in the food database.
    food_item_id: Mapped[int | None] = mapped_column(
        ForeignKey("food_items.id", ondelete="SET NULL"), index=True
    )
    category_id: Mapped[int | None] = mapped_column(
        ForeignKey("food_categories.id", ondelete="SET NULL")
    )
    name: Mapped[str] = mapped_column(String(150))
    quantity: Mapped[float] = mapped_column(Numeric(10, 2, asdecimal=False))
    unit: Mapped[GroceryUnit] = enum_column(GroceryUnit, "unit")
    estimated_cost_inr: Mapped[float | None] = mapped_column(Numeric(10, 2, asdecimal=False))
    is_purchased: Mapped[bool] = mapped_column(default=False, server_default=false())
    is_custom: Mapped[bool] = mapped_column(default=False, server_default=false())
    position: Mapped[int] = mapped_column(default=0, server_default=text("0"))

    grocery_list: Mapped[GroceryList] = relationship(back_populates="items")
    food_item: Mapped[FoodItem | None] = relationship()
    category: Mapped[FoodCategory | None] = relationship()
