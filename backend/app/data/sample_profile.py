"""The editable sample profile every guest account starts with.

It describes the brief's main audience: a student who wants to gain weight on a vegetarian
diet and a small food budget. Guests are told it is sample data and can change any field.
"""

from typing import Any

from app.core.enums import (
    ActivityLevel,
    DailyActivity,
    DietPreference,
    ExperienceLevel,
    FitnessGoal,
    Gender,
)

GUEST_DISPLAY_NAME = "Guest"

SAMPLE_PROFILE: dict[str, Any] = {
    "age": 21,
    "gender": Gender.FEMALE,
    "height_cm": 160.0,
    "current_weight_kg": 52.0,
    "target_weight_kg": 56.0,
    "body_fat_pct": None,
    "activity_level": ActivityLevel.LIGHTLY_ACTIVE,
    "daily_activity": DailyActivity.DESK_OR_STUDY,
    "workout_days_per_week": 3,
    "workout_experience": ExperienceLevel.BEGINNER,
    "fitness_goal": FitnessGoal.WEIGHT_GAIN,
    "diet_preference": DietPreference.VEGETARIAN,
    "daily_budget_inr": 150.0,
    "meals_per_day": 5,
    "is_pregnant_or_breastfeeding": False,
    "has_medical_condition": False,
}
