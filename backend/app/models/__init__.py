"""Import every model so that `Base.metadata` knows all tables (Alembic relies on this)."""

from app.models.chat import ChatMessage
from app.models.diary import FoodDiaryEntry
from app.models.diet import DietMeal, DietMealItem, DietPlan
from app.models.food import (
    FoodAllergen,
    FoodCategory,
    FoodItem,
    Recipe,
    RecipeIngredient,
    UserFoodPrice,
)
from app.models.grocery import GroceryItem, GroceryList
from app.models.progress import ProgressRecord
from app.models.rate_limit import RateLimitEvent
from app.models.user import User, UserAllergy, UserFoodPreference, UserProfile
from app.models.workout import (
    Exercise,
    ExerciseEquipment,
    WorkoutPlan,
    WorkoutPlanDay,
    WorkoutPlanExercise,
    WorkoutSession,
)

__all__ = [
    "ChatMessage",
    "DietMeal",
    "DietMealItem",
    "DietPlan",
    "Exercise",
    "ExerciseEquipment",
    "FoodAllergen",
    "FoodCategory",
    "FoodDiaryEntry",
    "FoodItem",
    "GroceryItem",
    "GroceryList",
    "ProgressRecord",
    "RateLimitEvent",
    "Recipe",
    "RecipeIngredient",
    "User",
    "UserAllergy",
    "UserFoodPreference",
    "UserFoodPrice",
    "UserProfile",
    "WorkoutPlan",
    "WorkoutPlanDay",
    "WorkoutPlanExercise",
    "WorkoutSession",
]
