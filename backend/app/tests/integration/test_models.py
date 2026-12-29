"""Schema tests: tables exist and the database itself enforces the key business rules."""

from datetime import date
from typing import Any

import pytest
from sqlalchemy import Engine, func, inspect, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.enums import (
    ActivityLevel,
    Allergen,
    DailyActivity,
    DietPreference,
    ExperienceLevel,
    FitnessGoal,
    FoodKind,
    Gender,
    MealRole,
    MealType,
    PreparationState,
)
from app.models import (
    DietPlan,
    FoodCategory,
    FoodDiaryEntry,
    FoodItem,
    ProgressRecord,
    User,
    UserAllergy,
    UserProfile,
)

EXPECTED_TABLES = {
    "users",
    "user_profiles",
    "user_allergies",
    "user_food_preferences",
    "food_categories",
    "food_items",
    "food_allergens",
    "user_food_prices",
    "recipes",
    "recipe_ingredients",
    "diet_plans",
    "diet_meals",
    "diet_meal_items",
    "food_diary",
    "exercises",
    "exercise_equipment",
    "workout_plans",
    "workout_plan_days",
    "workout_plan_exercises",
    "workout_sessions",
    "progress_records",
    "grocery_lists",
    "grocery_items",
    "chat_history",
    "rate_limit_events",
}


def make_user(session: Session, email: str = "asha@example.com") -> User:
    user = User(email=email, password_hash="not-a-real-hash", full_name="Asha Rao")
    session.add(user)
    session.commit()
    return user


def profile_fields(**overrides: Any) -> dict[str, Any]:
    fields: dict[str, Any] = {
        "age": 21,
        "gender": Gender.FEMALE,
        "height_cm": 160.0,
        "current_weight_kg": 52.0,
        "target_weight_kg": 56.0,
        "activity_level": ActivityLevel.LIGHTLY_ACTIVE,
        "daily_activity": DailyActivity.DESK_OR_STUDY,
        "workout_days_per_week": 3,
        "workout_experience": ExperienceLevel.BEGINNER,
        "fitness_goal": FitnessGoal.WEIGHT_GAIN,
        "diet_preference": DietPreference.VEGETARIAN,
        "daily_budget_inr": 150.0,
        "meals_per_day": 5,
    }
    fields.update(overrides)
    return fields


def food_fields(category: FoodCategory, **overrides: Any) -> dict[str, Any]:
    fields: dict[str, Any] = {
        "name": "Test food",
        "category_id": category.id,
        "kind": FoodKind.BASE,
        "diet_class": DietPreference.VEGAN,
        "preparation": PreparationState.RAW,
        "meal_role": MealRole.PROTEIN,
        "serving_size_g": 100.0,
        "kcal_per_100g": 100.0,
        "protein_per_100g": 10.0,
        "carbs_per_100g": 10.0,
        "fat_per_100g": 2.0,
        "fibre_per_100g": 1.0,
        "source": "Test fixture",
    }
    fields.update(overrides)
    return fields


def plan_fields(user: User, **overrides: Any) -> dict[str, Any]:
    fields: dict[str, Any] = {
        "user_id": user.id,
        "name": "Plan",
        "target_kcal": 2200.0,
        "target_protein_g": 90.0,
        "target_carbs_g": 300.0,
        "target_fat_g": 60.0,
        "daily_budget_inr": 150.0,
        "diet_preference": DietPreference.VEGETARIAN,
        "fitness_goal": FitnessGoal.WEIGHT_GAIN,
    }
    fields.update(overrides)
    return fields


@pytest.fixture
def category(db_session: Session) -> FoodCategory:
    cat = FoodCategory(name="Pulses & Legumes", slug="pulses-legumes")
    db_session.add(cat)
    db_session.commit()
    return cat


def test_all_tables_are_created(engine: Engine) -> None:
    assert set(inspect(engine).get_table_names()) == EXPECTED_TABLES


def test_enum_values_are_stored_as_lowercase_strings(db_session: Session) -> None:
    user = make_user(db_session)
    db_session.add(UserProfile(user_id=user.id, **profile_fields()))
    db_session.commit()

    stored = db_session.execute(text("SELECT gender, fitness_goal FROM user_profiles")).one()
    assert tuple(stored) == ("female", "weight_gain")


@pytest.mark.parametrize(
    "overrides",
    [
        {"age": 8},
        {"height_cm": 40.0},
        {"current_weight_kg": 500.0},
        {"body_fat_pct": 90.0},
        {"meals_per_day": 7},
        {"daily_budget_inr": 0.0},
    ],
)
def test_profile_rejects_out_of_range_values(db_session: Session, overrides: dict) -> None:
    user = make_user(db_session)
    db_session.add(UserProfile(user_id=user.id, **profile_fields(**overrides)))
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_email_must_be_stored_lowercase(db_session: Session) -> None:
    db_session.add(User(email="Asha@Example.com", password_hash="x", full_name="Asha"))
    with pytest.raises(IntegrityError):
        db_session.commit()


@pytest.mark.parametrize(
    "fields",
    [
        {"is_guest": False},  # registered account without credentials
        {"is_guest": True, "email": "guest@example.com", "password_hash": "x"},  # guest with them
        {"is_guest": False, "email": "half@example.com"},  # email but no password
    ],
)
def test_guest_and_registered_accounts_keep_their_shape(db_session: Session, fields: dict) -> None:
    db_session.add(User(full_name="Someone", **fields))
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_guest_accounts_need_no_email(db_session: Session) -> None:
    db_session.add_all([User(full_name="Guest", is_guest=True) for _ in range(2)])
    db_session.commit()  # NULL emails do not collide with the unique index


def test_email_is_unique(db_session: Session) -> None:
    make_user(db_session, "same@example.com")
    db_session.add(User(email="same@example.com", password_hash="x", full_name="Other"))
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_custom_food_requires_owner(db_session: Session, category: FoodCategory) -> None:
    db_session.add(FoodItem(**food_fields(category, kind=FoodKind.CUSTOM, owner_id=None)))
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_food_macros_cannot_exceed_100g_per_100g(
    db_session: Session, category: FoodCategory
) -> None:
    db_session.add(
        FoodItem(**food_fields(category, protein_per_100g=60, carbs_per_100g=50, fat_per_100g=5))
    )
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_food_price_needs_quantity(db_session: Session, category: FoodCategory) -> None:
    db_session.add(FoodItem(**food_fields(category, price_inr=40.0, price_quantity_g=None)))
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_own_food_names_are_unique_among_active_foods(
    db_session: Session, category: FoodCategory
) -> None:
    owner = make_user(db_session)
    custom = {"kind": FoodKind.CUSTOM, "owner_id": owner.id}
    deleted = FoodItem(**food_fields(category, name="Protein bar", is_active=False, **custom))
    active = FoodItem(**food_fields(category, name="Protein bar", **custom))
    db_session.add_all([deleted, active])
    db_session.commit()  # a deleted food frees its name

    db_session.add(FoodItem(**food_fields(category, name="PROTEIN BAR", **custom)))
    with pytest.raises(IntegrityError):  # any letter case
        db_session.commit()


def test_only_one_active_diet_plan_per_user(db_session: Session) -> None:
    user = make_user(db_session)
    db_session.add(DietPlan(**plan_fields(user, is_active=True)))
    db_session.add(DietPlan(**plan_fields(user, is_active=False)))
    db_session.commit()

    db_session.add(DietPlan(**plan_fields(user, is_active=True)))
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_one_progress_record_per_day(db_session: Session) -> None:
    user = make_user(db_session)
    db_session.add(ProgressRecord(user_id=user.id, recorded_on=date(2025, 1, 1), weight_kg=60))
    db_session.commit()

    db_session.add(ProgressRecord(user_id=user.id, recorded_on=date(2025, 1, 1), weight_kg=61))
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_deleting_a_user_removes_all_their_private_data(
    db_session: Session, category: FoodCategory
) -> None:
    user = make_user(db_session)
    other = make_user(db_session, "other@example.com")
    custom_food = FoodItem(
        **food_fields(category, name="My shake", kind=FoodKind.CUSTOM, owner_id=user.id)
    )
    db_session.add_all(
        [
            UserProfile(user_id=user.id, **profile_fields()),
            UserAllergy(user_id=user.id, allergen=Allergen.PEANUT),
            ProgressRecord(user_id=user.id, recorded_on=date(2025, 1, 1), weight_kg=52),
            ProgressRecord(user_id=other.id, recorded_on=date(2025, 1, 1), weight_kg=70),
            custom_food,
        ]
    )
    db_session.commit()
    db_session.add(
        FoodDiaryEntry(
            user_id=user.id,
            entry_date=date(2025, 1, 1),
            meal_type=MealType.BREAKFAST,
            food_item_id=custom_food.id,
            quantity_g=250,
            kcal=250,
            protein_g=25,
            carbs_g=25,
            fat_g=5,
            fibre_g=2,
        )
    )
    db_session.commit()

    # A single DELETE: the database cascades to profile, allergies, progress, custom foods
    # and diary entries, even though diary entries also reference the deleted custom food.
    db_session.execute(text("DELETE FROM users WHERE id = :id"), {"id": user.id})
    db_session.commit()
    db_session.expire_all()

    def count(model: type) -> int:
        return db_session.scalar(select(func.count()).select_from(model)) or 0

    assert count(UserProfile) == 0
    assert count(UserAllergy) == 0
    assert count(FoodDiaryEntry) == 0
    assert count(FoodItem) == 0
    assert count(ProgressRecord) == 1  # the other user's record is untouched
