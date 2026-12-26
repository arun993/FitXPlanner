"""GET/PUT /profile: validation, replacement semantics, food preferences and data isolation."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import UserAllergy
from app.tests.integration.helpers import (
    VALID_PROFILE,
    bearer,
    field_errors,
    make_food,
    me,
    register,
)


def put_profile(client: TestClient, token: str, **changes: object):  # noqa: ANN201
    return client.put("/api/v1/profile", json={**VALID_PROFILE, **changes}, headers=bearer(token))


def test_profile_needs_sign_in(client: TestClient) -> None:
    assert client.get("/api/v1/profile").status_code == 401
    assert client.put("/api/v1/profile", json=VALID_PROFILE).status_code == 401


def test_new_accounts_have_no_profile_yet(client: TestClient) -> None:
    response = client.get("/api/v1/profile", headers=bearer(register(client)))

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_saving_the_profile_finishes_onboarding(client: TestClient) -> None:
    token = register(client)

    response = put_profile(client, token)

    assert response.status_code == 200
    body = response.json()
    for field in ("age", "gender", "fitness_goal", "diet_preference", "daily_budget_inr"):
        assert body[field] == VALID_PROFILE[field]
    assert body["allergies"] == []
    assert body["preferred_foods"] == body["disliked_foods"] == []
    assert me(client, token)["has_profile"] is True
    assert client.get("/api/v1/profile", headers=bearer(token)).json() == body


def test_put_replaces_the_whole_profile(client: TestClient, db_session: Session) -> None:
    token = register(client)
    put_profile(client, token, allergies=["peanut", "milk", "peanut"], body_fat_pct=22.0)

    response = put_profile(client, token, allergies=["milk", "soy"], body_fat_pct=None)

    assert response.status_code == 200
    assert response.json()["allergies"] == ["milk", "soy"]
    assert response.json()["body_fat_pct"] is None
    assert db_session.scalar(select(func.count()).select_from(UserAllergy)) == 2


def test_values_are_rounded_to_the_stored_precision(client: TestClient) -> None:
    response = put_profile(
        client,
        register(client),
        height_cm=175.04,
        current_weight_kg=82.006,
        daily_budget_inr=149.999,
    )

    assert response.status_code == 200
    body = response.json()
    assert (body["height_cm"], body["current_weight_kg"], body["daily_budget_inr"]) == (
        175.0,
        82.01,
        150.0,
    )


@pytest.mark.parametrize(
    ("changes", "field"),
    [
        ({"age": 12}, "body.age"),
        ({"height_cm": 90}, "body.height_cm"),
        ({"body_fat_pct": 80}, "body.body_fat_pct"),
        ({"workout_days_per_week": 8}, "body.workout_days_per_week"),
        ({"meals_per_day": 6}, "body.meals_per_day"),
        ({"daily_budget_inr": 0}, "body.daily_budget_inr"),
        ({"diet_preference": "keto"}, "body.diet_preference"),
        ({"allergies": ["pollen"]}, "body.allergies.0"),
        ({"favourite_colour": "green"}, "body.favourite_colour"),
    ],
)
def test_profile_validation(client: TestClient, changes: dict, field: str) -> None:
    response = put_profile(client, register(client), **changes)

    assert response.status_code == 422
    assert field in field_errors(response)


@pytest.mark.parametrize(
    ("goal", "current", "target", "message"),
    [
        (
            "weight_loss",
            82.0,
            85.0,
            "For weight loss, the target must be below your current weight",
        ),
        (
            "weight_gain",
            52.0,
            50.0,
            "For weight gain, the target must be above your current weight",
        ),
    ],
)
def test_target_weight_must_match_the_goal(
    client: TestClient, goal: str, current: float, target: float, message: str
) -> None:
    response = put_profile(
        client,
        register(client),
        fitness_goal=goal,
        current_weight_kg=current,
        target_weight_kg=target,
    )

    assert response.status_code == 422
    assert message in field_errors(response)["body.target_weight_kg"]


def test_maintenance_allows_any_target(client: TestClient) -> None:
    response = put_profile(
        client, register(client), fitness_goal="weight_maintenance", target_weight_kg=82.0
    )

    assert response.status_code == 200


def test_food_preferences_accept_system_foods_and_own_custom_foods(
    client: TestClient, db_session: Session
) -> None:
    token = register(client)
    user_id = me(client, token)["id"]
    soya = make_food(db_session, "Soya chunks")
    shake = make_food(db_session, "My protein shake", owner_id=user_id)

    response = put_profile(
        client, token, preferred_food_ids=[soya.id], disliked_food_ids=[shake.id]
    )

    assert response.status_code == 200
    assert response.json()["preferred_foods"] == [{"id": soya.id, "name": "Soya chunks"}]
    assert response.json()["disliked_foods"] == [{"id": shake.id, "name": "My protein shake"}]

    swapped = put_profile(client, token, preferred_food_ids=[shake.id], disliked_food_ids=[soya.id])
    assert swapped.json()["preferred_foods"] == [{"id": shake.id, "name": "My protein shake"}]


def test_other_users_foods_look_like_unknown_foods(client: TestClient, db_session: Session) -> None:
    other_id = me(client, register(client, email="ravi@example.com"))["id"]
    secret_food = make_food(db_session, "Ravi's recipe", owner_id=other_id)
    token = register(client)

    response = put_profile(client, token, preferred_food_ids=[secret_food.id, 99_999])

    assert response.status_code == 422
    assert field_errors(response) == {
        "body.preferred_food_ids": f"Unknown food: {secret_food.id}, 99999"
    }


def test_a_food_cannot_be_preferred_and_disliked(client: TestClient, db_session: Session) -> None:
    food = make_food(db_session, "Paneer")

    response = put_profile(
        client, register(client), preferred_food_ids=[food.id], disliked_food_ids=[food.id]
    )

    assert response.status_code == 422
    assert "body.disliked_food_ids" in field_errors(response)


def test_profiles_are_private(client: TestClient) -> None:
    asha = register(client)
    ravi = register(client, email="ravi@example.com", full_name="Ravi Kumar")
    put_profile(client, asha, age=30)

    assert client.get("/api/v1/profile", headers=bearer(ravi)).status_code == 404
    put_profile(client, ravi, age=40)
    assert client.get("/api/v1/profile", headers=bearer(asha)).json()["age"] == 30
