"""Request helpers and sample data shared by the API tests."""

from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.enums import DietPreference, FoodKind, MealRole, PreparationState
from app.models import FoodCategory, FoodItem

PASSWORD = "correct horse battery"

VALID_PROFILE: dict[str, Any] = {
    "age": 24,
    "gender": "male",
    "height_cm": 175.0,
    "current_weight_kg": 82.0,
    "target_weight_kg": 76.0,
    "body_fat_pct": 22.0,
    "activity_level": "moderately_active",
    "daily_activity": "standing_or_walking",
    "workout_days_per_week": 4,
    "workout_experience": "intermediate",
    "fitness_goal": "weight_loss",
    "diet_preference": "eggetarian",
    "daily_budget_inr": 200.0,
    "meals_per_day": 4,
    "is_pregnant_or_breastfeeding": False,
    "has_medical_condition": False,
    "allergies": [],
    "preferred_food_ids": [],
    "disliked_food_ids": [],
}


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def register(
    client: TestClient,
    email: str = "asha@example.com",
    password: str = PASSWORD,
    full_name: str = "Asha Rao",
) -> str:
    response = client.post(
        "/api/v1/auth/register",
        json={"full_name": full_name, "email": email, "password": password},
    )
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


def login(client: TestClient, email: str, password: str = PASSWORD):  # noqa: ANN201
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def start_guest(client: TestClient) -> str:
    response = client.post("/api/v1/auth/guest")
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


def me(client: TestClient, token: str) -> dict[str, Any]:
    response = client.get("/api/v1/auth/me", headers=bearer(token))
    assert response.status_code == 200, response.text
    return response.json()


def field_errors(response) -> dict[str, str]:  # noqa: ANN001
    """{"body.age": "Input should be ..."} from the error envelope."""
    return {item["field"]: item["message"] for item in response.json()["error"]["details"] or []}


def make_food(db: Session, name: str, owner_id: int | None = None) -> FoodItem:
    category = db.query(FoodCategory).first()
    if category is None:
        category = FoodCategory(name="Pulses & Legumes", slug="pulses-legumes")
        db.add(category)
        db.flush()
    food = FoodItem(
        name=name,
        category_id=category.id,
        owner_id=owner_id,
        kind=FoodKind.CUSTOM if owner_id else FoodKind.BASE,
        diet_class=DietPreference.VEGAN,
        preparation=PreparationState.RAW,
        meal_role=MealRole.PROTEIN,
        serving_size_g=100.0,
        kcal_per_100g=345.0,
        protein_per_100g=52.0,
        carbs_per_100g=33.0,
        fat_per_100g=0.5,
        fibre_per_100g=13.0,
        source="Test fixture",
    )
    db.add(food)
    db.commit()
    return food
