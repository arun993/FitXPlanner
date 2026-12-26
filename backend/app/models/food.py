"""Food composition, categories, allergens, prices and recipes.

All nutrient columns are per 100 g of edible portion. Quantities everywhere else in the
system are grams, so nutrition for any quantity is a single multiplication.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    false,
    func,
    text,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import Allergen, DietPreference, FoodKind, MealRole, PreparationState
from app.database.base import Base
from app.models.mixins import TimestampMixin, enum_column

if TYPE_CHECKING:
    from app.models.user import User


class FoodCategory(Base):
    __tablename__ = "food_categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(60), unique=True)
    slug: Mapped[str] = mapped_column(String(60), unique=True)
    description: Mapped[str | None] = mapped_column(String(255))
    sort_order: Mapped[int] = mapped_column(default=0, server_default=text("0"))

    foods: Mapped[list[FoodItem]] = relationship(back_populates="category")


class FoodItem(TimestampMixin, Base):
    __tablename__ = "food_items"
    __table_args__ = (
        # A user cannot have two active foods with the same name (any letter case). Deleted
        # custom foods are kept for history (is_active = false) and free their name.
        Index(
            "uq_food_items_owner_name_active",
            "owner_id",
            func.lower(text("name")),
            unique=True,
            postgresql_where=text("is_active"),
            sqlite_where=text("is_active"),
        ),
        CheckConstraint("kcal_per_100g BETWEEN 0 AND 900", name="kcal_range"),
        CheckConstraint(
            "protein_per_100g >= 0 AND carbs_per_100g >= 0 AND fat_per_100g >= 0 "
            "AND fibre_per_100g >= 0",
            name="macros_non_negative",
        ),
        # Per 100 g, the macronutrients cannot weigh more than 100 g (1 g rounding slack).
        CheckConstraint(
            "protein_per_100g + carbs_per_100g + fat_per_100g <= 101", name="macros_total"
        ),
        CheckConstraint("serving_size_g > 0", name="serving_size_positive"),
        # Explicit IS NOT NULL tests: a CHECK passes when its expression is NULL, so
        # "price_inr >= 0 AND price_quantity_g > 0" alone would accept a missing quantity.
        CheckConstraint(
            "(price_inr IS NULL AND price_quantity_g IS NULL) "
            "OR (price_inr IS NOT NULL AND price_quantity_g IS NOT NULL "
            "AND price_inr >= 0 AND price_quantity_g > 0)",
            name="price_pair",
        ),
        CheckConstraint(
            "portion_min_g IS NULL OR portion_max_g IS NULL OR portion_min_g <= portion_max_g",
            name="portion_bounds",
        ),
        CheckConstraint("portion_step_g IS NULL OR portion_step_g > 0", name="portion_step"),
        # System foods have no owner; user-created foods always do.
        CheckConstraint("kind <> 'base' OR owner_id IS NULL", name="base_has_no_owner"),
        CheckConstraint("kind <> 'custom' OR owner_id IS NOT NULL", name="custom_has_owner"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    # Stable identifier for system foods (referenced by seed data and meal templates).
    slug: Mapped[str | None] = mapped_column(String(120), unique=True)
    name: Mapped[str] = mapped_column(String(150), index=True)
    # Regional names and synonyms used only for search, e.g. "dahi, yogurt".
    search_aliases: Mapped[str | None] = mapped_column(String(255))
    category_id: Mapped[int] = mapped_column(ForeignKey("food_categories.id"), index=True)
    owner_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[FoodKind] = enum_column(FoodKind, "kind")
    diet_class: Mapped[DietPreference] = enum_column(DietPreference, "diet_class")
    preparation: Mapped[PreparationState] = enum_column(PreparationState, "preparation")
    meal_role: Mapped[MealRole] = enum_column(MealRole, "meal_role")

    # Serving, e.g. serving_unit="roti", serving_size_g=40
    serving_unit: Mapped[str] = mapped_column(String(30), default="g", server_default="g")
    serving_size_g: Mapped[float] = mapped_column(Numeric(7, 1, asdecimal=False))

    # Composition per 100 g
    kcal_per_100g: Mapped[float] = mapped_column(Numeric(6, 1, asdecimal=False))
    protein_per_100g: Mapped[float] = mapped_column(Numeric(5, 2, asdecimal=False))
    carbs_per_100g: Mapped[float] = mapped_column(Numeric(5, 2, asdecimal=False))
    fat_per_100g: Mapped[float] = mapped_column(Numeric(5, 2, asdecimal=False))
    fibre_per_100g: Mapped[float] = mapped_column(
        Numeric(5, 2, asdecimal=False), default=0, server_default=text("0")
    )
    sugar_per_100g: Mapped[float | None] = mapped_column(Numeric(5, 2, asdecimal=False))
    sodium_mg_per_100g: Mapped[float | None] = mapped_column(Numeric(7, 1, asdecimal=False))
    calcium_mg_per_100g: Mapped[float | None] = mapped_column(Numeric(7, 1, asdecimal=False))
    iron_mg_per_100g: Mapped[float | None] = mapped_column(Numeric(6, 2, asdecimal=False))

    # Estimated retail price: price_inr buys price_quantity_g grams (e.g. ₹70 per 1030 g = 1 L
    # of milk). NULL for recipes, whose cost is derived from their ingredients.
    price_inr: Mapped[float | None] = mapped_column(Numeric(8, 2, asdecimal=False))
    price_quantity_g: Mapped[float | None] = mapped_column(Numeric(8, 1, asdecimal=False))
    price_unit_label: Mapped[str | None] = mapped_column(String(40))

    # Realistic portion limits used by the diet optimiser (NULL = role defaults).
    portion_min_g: Mapped[float | None] = mapped_column(Numeric(6, 1, asdecimal=False))
    portion_max_g: Mapped[float | None] = mapped_column(Numeric(6, 1, asdecimal=False))
    portion_step_g: Mapped[float | None] = mapped_column(Numeric(6, 1, asdecimal=False))

    # Provenance, e.g. source="IFCT 2017", source_ref="A015"
    source: Mapped[str] = mapped_column(String(100))
    source_ref: Mapped[str | None] = mapped_column(String(100))
    # Caveats shown with the food, e.g. "Values are for defatted soy flour".
    notes: Mapped[str | None] = mapped_column(String(300))
    # Everyday foods: listed first in search results and shown before the user searches.
    is_common: Mapped[bool] = mapped_column(default=False, server_default=false())
    is_active: Mapped[bool] = mapped_column(default=True, server_default=true())

    category: Mapped[FoodCategory] = relationship(back_populates="foods")
    owner: Mapped[User | None] = relationship()
    allergens: Mapped[list[FoodAllergen]] = relationship(
        back_populates="food_item", cascade="all, delete-orphan", passive_deletes=True
    )
    recipe: Mapped[Recipe | None] = relationship(
        back_populates="food_item",
        cascade="all, delete-orphan",
        passive_deletes=True,
        foreign_keys="Recipe.food_item_id",
    )

    def __repr__(self) -> str:
        return f"FoodItem(id={self.id!r}, name={self.name!r})"


class FoodAllergen(Base):
    __tablename__ = "food_allergens"

    food_item_id: Mapped[int] = mapped_column(
        ForeignKey("food_items.id", ondelete="CASCADE"), primary_key=True
    )
    allergen: Mapped[Allergen] = enum_column(Allergen, "allergen", primary_key=True, index=True)

    food_item: Mapped[FoodItem] = relationship(back_populates="allergens")


class UserFoodPrice(TimestampMixin, Base):
    """A user's own price for a food, overriding the default estimate."""

    __tablename__ = "user_food_prices"
    __table_args__ = (
        CheckConstraint("price_inr >= 0", name="price_non_negative"),
        CheckConstraint("price_quantity_g > 0", name="quantity_positive"),
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    food_item_id: Mapped[int] = mapped_column(
        ForeignKey("food_items.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    price_inr: Mapped[float] = mapped_column(Numeric(8, 2, asdecimal=False))
    price_quantity_g: Mapped[float] = mapped_column(Numeric(8, 1, asdecimal=False))

    food_item: Mapped[FoodItem] = relationship()


class Recipe(TimestampMixin, Base):
    """Ingredients and yield of a dish. Its nutrition is stored on the linked food item
    (kind='recipe'), computed as the sum of ingredient nutrients divided by the cooked yield.
    """

    __tablename__ = "recipes"
    __table_args__ = (
        CheckConstraint("total_yield_g > 0", name="yield_positive"),
        CheckConstraint("servings >= 1", name="servings_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    food_item_id: Mapped[int] = mapped_column(
        ForeignKey("food_items.id", ondelete="CASCADE"), unique=True
    )
    # Weight of the finished dish (e.g. 100 g raw rice -> about 300 g cooked rice).
    total_yield_g: Mapped[float] = mapped_column(Numeric(7, 1, asdecimal=False))
    servings: Mapped[int] = mapped_column(default=1, server_default=text("1"))
    instructions: Mapped[str | None] = mapped_column(Text)

    food_item: Mapped[FoodItem] = relationship(back_populates="recipe", foreign_keys=[food_item_id])
    ingredients: Mapped[list[RecipeIngredient]] = relationship(
        back_populates="recipe",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="RecipeIngredient.position",
    )


class RecipeIngredient(Base):
    __tablename__ = "recipe_ingredients"
    __table_args__ = (
        UniqueConstraint("recipe_id", "food_item_id"),
        CheckConstraint("quantity_g > 0", name="quantity_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    recipe_id: Mapped[int] = mapped_column(ForeignKey("recipes.id", ondelete="CASCADE"), index=True)
    # Default ON DELETE (NO ACTION): an ingredient in use cannot be removed.
    food_item_id: Mapped[int] = mapped_column(ForeignKey("food_items.id"), index=True)
    quantity_g: Mapped[float] = mapped_column(Numeric(7, 1, asdecimal=False))
    position: Mapped[int] = mapped_column(default=0, server_default=text("0"))

    recipe: Mapped[Recipe] = relationship(back_populates="ingredients")
    food_item: Mapped[FoodItem] = relationship(foreign_keys=[food_item_id])
