"""Enumerations shared by models, schemas and services.

Stored as VARCHAR + CHECK constraint (non-native enums), so adding a value is a simple
migration on any database and does not need PostgreSQL's ALTER TYPE.
"""

from enum import StrEnum


class Gender(StrEnum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"


class ActivityLevel(StrEnum):
    """Physical activity level; maps to the TDEE activity factor."""

    SEDENTARY = "sedentary"
    LIGHTLY_ACTIVE = "lightly_active"
    MODERATELY_ACTIVE = "moderately_active"
    VERY_ACTIVE = "very_active"
    EXTRA_ACTIVE = "extra_active"


class DailyActivity(StrEnum):
    """What the user's day mostly looks like outside workouts."""

    DESK_OR_STUDY = "desk_or_study"
    STANDING_OR_WALKING = "standing_or_walking"
    PHYSICALLY_DEMANDING = "physically_demanding"


class ExperienceLevel(StrEnum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class FitnessGoal(StrEnum):
    WEIGHT_GAIN = "weight_gain"
    WEIGHT_LOSS = "weight_loss"
    MUSCLE_BUILDING = "muscle_building"
    WEIGHT_MAINTENANCE = "weight_maintenance"
    GENERAL_FITNESS = "general_fitness"


class DietPreference(StrEnum):
    """Also used as a food's *diet class*: the most restrictive diet that allows it."""

    VEGAN = "vegan"
    VEGETARIAN = "vegetarian"
    EGGETARIAN = "eggetarian"
    NON_VEGETARIAN = "non_vegetarian"


# A food is allowed when DIET_RANK[food.diet_class] <= DIET_RANK[user.diet_preference].
DIET_RANK: dict[DietPreference, int] = {
    DietPreference.VEGAN: 0,
    DietPreference.VEGETARIAN: 1,
    DietPreference.EGGETARIAN: 2,
    DietPreference.NON_VEGETARIAN: 3,
}


class Allergen(StrEnum):
    MILK = "milk"
    EGG = "egg"
    PEANUT = "peanut"
    TREE_NUT = "tree_nut"
    SOY = "soy"
    GLUTEN = "gluten"
    FISH = "fish"
    SHELLFISH = "shellfish"
    SESAME = "sesame"
    MUSTARD = "mustard"


class FoodPreferenceKind(StrEnum):
    PREFERRED = "preferred"
    DISLIKED = "disliked"


class FoodKind(StrEnum):
    BASE = "base"  # system food with composition from a published table
    CUSTOM = "custom"  # user-defined food with user-entered composition
    RECIPE = "recipe"  # composition computed from recipe ingredients


class PreparationState(StrEnum):
    RAW = "raw"
    COOKED = "cooked"
    PACKAGED = "packaged"


class MealRole(StrEnum):
    """The job a food does in a meal; replacements stay within the same role."""

    STAPLE = "staple"
    PROTEIN = "protein"
    DAIRY = "dairy"
    VEGETABLE = "vegetable"
    FRUIT = "fruit"
    FAT = "fat"
    MIXED_DISH = "mixed_dish"
    BEVERAGE = "beverage"
    OTHER = "other"


class MealType(StrEnum):
    BREAKFAST = "breakfast"
    MID_MORNING_SNACK = "mid_morning_snack"
    LUNCH = "lunch"
    EVENING_SNACK = "evening_snack"
    DINNER = "dinner"


class PlanStatus(StrEnum):
    DRAFT = "draft"
    SAVED = "saved"


class SplitType(StrEnum):
    FULL_BODY = "full_body"
    UPPER_LOWER = "upper_lower"
    PUSH_PULL_LEGS = "push_pull_legs"
    BEGINNER = "beginner"


class Equipment(StrEnum):
    BODYWEIGHT = "bodyweight"
    DUMBBELL = "dumbbell"
    BARBELL = "barbell"
    BENCH = "bench"
    MACHINE = "machine"
    CABLE = "cable"
    RESISTANCE_BAND = "resistance_band"
    KETTLEBELL = "kettlebell"
    PULL_UP_BAR = "pull_up_bar"


class MuscleGroup(StrEnum):
    CHEST = "chest"
    BACK = "back"
    SHOULDERS = "shoulders"
    BICEPS = "biceps"
    TRICEPS = "triceps"
    FOREARMS = "forearms"
    QUADRICEPS = "quadriceps"
    HAMSTRINGS = "hamstrings"
    GLUTES = "glutes"
    CALVES = "calves"
    CORE = "core"
    FULL_BODY = "full_body"


class MovementPattern(StrEnum):
    HORIZONTAL_PUSH = "horizontal_push"
    VERTICAL_PUSH = "vertical_push"
    HORIZONTAL_PULL = "horizontal_pull"
    VERTICAL_PULL = "vertical_pull"
    SQUAT = "squat"
    HINGE = "hinge"
    LUNGE = "lunge"
    ISOLATION = "isolation"
    CORE = "core"
    CARDIO = "cardio"


class GroceryUnit(StrEnum):
    GRAM = "g"
    KILOGRAM = "kg"
    MILLILITRE = "ml"
    LITRE = "l"
    PIECE = "piece"
    PACK = "pack"


class ChatRole(StrEnum):
    USER = "user"
    ASSISTANT = "assistant"
