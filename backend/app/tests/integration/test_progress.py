"""Progress check-ins: one a day, the newest one sets the profile's weight, goal completion,
weekly and monthly summaries with the diary's intake, validation and data isolation."""

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.seed_foods import seed_foods
from app.models import FoodItem
from app.services import progress_service
from app.tests.integration.helpers import VALID_PROFILE, bearer, field_errors, register

PROGRESS = "/api/v1/progress"


@pytest.fixture
def user(client: TestClient) -> str:
    """82 kg aiming for 76 kg (weight loss), body fat 22 %."""
    token = register(client)
    response = client.put("/api/v1/profile", json=VALID_PROFILE, headers=bearer(token))
    assert response.status_code == 200, response.text
    return token


def check_in(
    client: TestClient, token: str, day: str, weight: float, **extra: Any
) -> dict[str, Any]:
    response = client.post(
        PROGRESS, json={"recorded_on": day, "weight_kg": weight, **extra}, headers=bearer(token)
    )
    assert response.status_code == 201, response.text
    return response.json()


def profile(client: TestClient, token: str) -> dict[str, Any]:
    return client.get("/api/v1/profile", headers=bearer(token)).json()


def summary(client: TestClient, token: str, today: str = "2025-06-27") -> dict[str, Any]:
    response = client.get(f"{PROGRESS}/summary", params={"today": today}, headers=bearer(token))
    assert response.status_code == 200, response.text
    return response.json()


def test_progress_needs_sign_in(client: TestClient) -> None:
    assert client.get(f"{PROGRESS}/history").status_code == 401
    assert client.post(PROGRESS, json={}).status_code == 401


def test_a_check_in_with_measurements(client: TestClient, user: str) -> None:
    record = check_in(
        client,
        user,
        "2025-06-01",
        81.456,
        waist_cm=92.04,
        chest_cm=101,
        arm_cm=34.5,
        hip_cm=99,
        body_fat_pct=21.5,
        notes="  After a week of walking  ",
    )
    assert record["weight_kg"] == 81.46  # stored to 0.01 kg
    assert (record["waist_cm"], record["chest_cm"], record["arm_cm"], record["hip_cm"]) == (
        92.0,
        101,
        34.5,
        99,
    )
    assert (record["body_fat_pct"], record["notes"]) == (21.5, "After a week of walking")
    assert record["profile_updated"] is True


def test_the_newest_check_in_sets_the_profiles_weight_and_targets(
    client: TestClient, user: str
) -> None:
    before = client.get("/api/v1/calculator/body-analysis", headers=bearer(user)).json()

    check_in(client, user, "2025-06-10", 80, body_fat_pct=21)
    assert (profile(client, user)["current_weight_kg"], profile(client, user)["body_fat_pct"]) == (
        80,
        21,
    )
    after = client.get("/api/v1/calculator/body-analysis", headers=bearer(user)).json()
    assert after["calorie_target_kcal"] < before["calorie_target_kcal"]

    # An older check-in is history: the profile keeps the newest weight.
    older = check_in(client, user, "2025-06-01", 82)
    assert older["profile_updated"] is False
    assert profile(client, user)["current_weight_kg"] == 80

    # Without body fat, the profile keeps the last one given.
    newest = check_in(client, user, "2025-06-17", 79.4)
    assert newest["profile_updated"] is True
    assert (profile(client, user)["current_weight_kg"], profile(client, user)["body_fat_pct"]) == (
        79.4,
        21,
    )


def test_changing_and_deleting_check_ins_keeps_the_profile_on_the_newest(
    client: TestClient, user: str
) -> None:
    first = check_in(client, user, "2025-06-01", 82)
    second = check_in(client, user, "2025-06-08", 81)

    def put(record: dict[str, Any], **changes: Any):  # noqa: ANN202
        body = {"recorded_on": record["recorded_on"], "weight_kg": record["weight_kg"], **changes}
        return client.put(f"{PROGRESS}/{record['id']}", json=body, headers=bearer(user))

    response = put(first, weight_kg=82.5)
    assert response.status_code == 200, response.text
    assert response.json()["profile_updated"] is False
    response = put(second, weight_kg=80.6, waist_cm=90)
    assert (response.json()["profile_updated"], response.json()["waist_cm"]) == (True, 90)
    assert profile(client, user)["current_weight_kg"] == 80.6

    # Moving the newest check-in before the other makes the other the newest.
    response = put(second, recorded_on="2025-05-25", weight_kg=80.6)
    assert response.json()["profile_updated"] is True
    assert profile(client, user)["current_weight_kg"] == 82.5

    assert client.delete(f"{PROGRESS}/{first['id']}", headers=bearer(user)).status_code == 204
    assert profile(client, user)["current_weight_kg"] == 80.6
    # Deleting the last check-in leaves the profile as it is.
    assert client.delete(f"{PROGRESS}/{second['id']}", headers=bearer(user)).status_code == 204
    assert profile(client, user)["current_weight_kg"] == 80.6
    assert client.delete(f"{PROGRESS}/{second['id']}", headers=bearer(user)).status_code == 404


def test_one_check_in_a_day(client: TestClient, user: str) -> None:
    first = check_in(client, user, "2025-06-01", 82)
    second = check_in(client, user, "2025-06-02", 81.8)

    response = client.post(
        PROGRESS, json={"recorded_on": "2025-06-01", "weight_kg": 81}, headers=bearer(user)
    )
    assert response.status_code == 409
    assert response.json()["error"]["message"] == progress_service.SAME_DAY
    response = client.put(
        f"{PROGRESS}/{second['id']}",
        json={"recorded_on": first["recorded_on"], "weight_kg": 81},
        headers=bearer(user),
    )
    assert response.status_code == 409


def test_history_is_oldest_first_and_can_be_filtered(client: TestClient, user: str) -> None:
    for day, weight in (("2025-06-15", 80), ("2025-06-01", 82), ("2025-06-08", 81)):
        check_in(client, user, day, weight)

    history = client.get(f"{PROGRESS}/history", headers=bearer(user)).json()
    assert [row["recorded_on"] for row in history["items"]] == [
        "2025-06-01",
        "2025-06-08",
        "2025-06-15",
    ]
    assert history["total"] == 3
    filtered = client.get(
        f"{PROGRESS}/history",
        params={"start": "2025-06-02", "end": "2025-06-15"},
        headers=bearer(user),
    ).json()
    assert [row["weight_kg"] for row in filtered["items"]] == [81, 80]


@pytest.mark.parametrize(
    ("change", "field"),
    [
        ({"weight_kg": 24.9}, "body.weight_kg"),
        ({"weight_kg": 301}, "body.weight_kg"),
        ({"waist_cm": 251}, "body.waist_cm"),
        ({"arm_cm": 9}, "body.arm_cm"),
        ({"body_fat_pct": 71}, "body.body_fat_pct"),
        ({"notes": "x" * 501}, "body.notes"),
        ({"recorded_on": "1999-12-31"}, "body.recorded_on"),
        ({"height_cm": 170}, "body.height_cm"),
    ],
)
def test_check_in_validation(
    client: TestClient, user: str, change: dict[str, Any], field: str
) -> None:
    body = {"recorded_on": "2025-06-01", "weight_kg": 80, **change}
    response = client.post(PROGRESS, json=body, headers=bearer(user))
    assert response.status_code == 422
    assert field in field_errors(response)


def test_a_future_check_in_is_refused(client: TestClient, user: str) -> None:
    later = datetime.now(UTC).date() + timedelta(days=2)
    response = client.post(
        PROGRESS, json={"recorded_on": later.isoformat(), "weight_kg": 80}, headers=bearer(user)
    )
    assert response.status_code == 422
    assert field_errors(response) == {"body.recorded_on": "The date cannot be in the future"}


# --- Summary -------------------------------------------------------------------------------


def test_no_goal_before_the_first_check_in(client: TestClient, user: str) -> None:
    result = summary(client, user)
    assert result["goal"] is None
    assert (len(result["weeks"]), len(result["months"])) == (8, 6)
    assert all(row["check_ins"] == 0 for row in result["weeks"])
    assert result["target_kcal"] > 0


def test_goal_completion_runs_from_the_first_check_in_to_the_target(
    client: TestClient, user: str
) -> None:
    check_in(client, user, "2025-05-26", 82)
    check_in(client, user, "2025-06-20", 79)

    goal = summary(client, user)["goal"]
    assert goal == {
        "direction": "lose",
        "start_date": "2025-05-26",
        "start_weight_kg": 82,
        "current_date": "2025-06-20",
        "current_weight_kg": 79,
        "target_weight_kg": 76,
        "change_kg": -3,
        "remaining_kg": -3,
        "completion_pct": 50,
        "reached": False,
    }


def test_weekly_and_monthly_summaries_include_the_diarys_intake(
    client: TestClient, user: str, db_session: Session
) -> None:
    seed_foods(db_session)
    rice = db_session.scalar(select(FoodItem).where(FoodItem.slug == "dish-rice-white-cooked"))
    assert rice is not None
    for day, grams in (("2025-06-23", 1000), ("2025-06-24", 1200), ("2025-06-10", 800)):
        response = client.post(
            "/api/v1/diary",
            json={"entry_date": day, "meal_type": "lunch", "food_id": rice.id, "quantity_g": grams},
            headers=bearer(user),
        )
        assert response.status_code == 201, response.text
    check_in(client, user, "2025-06-16", 81)
    check_in(client, user, "2025-06-23", 80.4)
    check_in(client, user, "2025-06-26", 80)

    result = summary(client, user, today="2025-06-27")  # a Friday
    this_week, last_week = result["weeks"][:2]
    assert (this_week["start"], this_week["end"]) == ("2025-06-23", "2025-06-27")
    assert (this_week["check_ins"], this_week["average_weight_kg"]) == (2, 80.2)
    assert this_week["weight_change_kg"] == -1
    assert this_week["logged_days"] == 2
    assert this_week["average_kcal"] == pytest.approx(rice.kcal_per_100g * 11, abs=0.2)
    assert (last_week["start"], last_week["check_ins"], last_week["weight_change_kg"]) == (
        "2025-06-16",
        1,
        None,
    )
    june = result["months"][0]
    assert (june["start"], june["end"], june["check_ins"], june["logged_days"]) == (
        "2025-06-01",
        "2025-06-27",
        3,
        3,
    )
    assert result["months"][1]["start"] == "2025-05-01"


def test_another_users_check_ins_stay_private(client: TestClient, user: str) -> None:
    record = check_in(client, user, "2025-06-01", 81)
    other = register(client, email="other@example.com")
    client.put("/api/v1/profile", json=VALID_PROFILE, headers=bearer(other))

    assert client.get(f"{PROGRESS}/history", headers=bearer(other)).json()["total"] == 0
    assert summary(client, other)["goal"] is None
    body = {"recorded_on": "2025-06-01", "weight_kg": 70}
    assert (
        client.put(f"{PROGRESS}/{record['id']}", json=body, headers=bearer(other)).status_code
        == 404
    )
    assert client.delete(f"{PROGRESS}/{record['id']}", headers=bearer(other)).status_code == 404
    # The same date is free for the other user.
    assert check_in(client, other, "2025-06-01", 70)["profile_updated"] is True
    assert profile(client, user)["current_weight_kg"] == 81


def test_check_ins_are_limited(
    client: TestClient, user: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(progress_service, "MAX_RECORDS", 1)
    check_in(client, user, "2025-06-01", 81)
    response = client.post(
        PROGRESS, json={"recorded_on": "2025-06-02", "weight_kg": 80}, headers=bearer(user)
    )
    assert response.status_code == 409
