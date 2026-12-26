"""Workout plans: generation from the profile and equipment, the exercise library and its
seed, completed workouts, safety notes, validation and data isolation."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.enums import Equipment
from app.data import exercises as library
from app.database import seed_exercises as seed_module
from app.database.seed_exercises import seed_exercises
from app.models import Exercise
from app.services import workout_service
from app.tests.integration.helpers import (
    VALID_PROFILE,
    bearer,
    field_errors,
    register,
    start_guest,
)

WORKOUTS = "/api/v1/workouts"
GYM = [
    "barbell",
    "bench",
    "cable",
    "dumbbell",
    "kettlebell",
    "machine",
    "pull_up_bar",
    "resistance_band",
]  # noqa: E501


@pytest.fixture
def seeded(db_session: Session) -> None:
    seed_exercises(db_session)


@pytest.fixture
def guest(client: TestClient, seeded: None) -> str:
    return start_guest(client)  # weight gain, beginner, 3 workout days


def with_profile(client: TestClient, email: str = "asha@example.com", **changes: Any) -> str:
    token = register(client, email=email)
    response = client.put(
        "/api/v1/profile", json={**VALID_PROFILE, **changes}, headers=bearer(token)
    )
    assert response.status_code == 200, response.text
    return token


def generate(client: TestClient, token: str, **body: Any) -> dict[str, Any]:
    response = client.post(f"{WORKOUTS}/generate", json=body, headers=bearer(token))
    assert response.status_code == 201, response.text
    return response.json()


def exercises_of(plan: dict[str, Any]) -> list[dict[str, Any]]:
    return [row["exercise"] for day in plan["days"] for row in day["exercises"]]


# --- Generation ----------------------------------------------------------------------------


def test_workouts_need_sign_in_and_a_profile(client: TestClient, seeded: None) -> None:
    assert client.get(WORKOUTS).status_code == 401
    token = register(client)
    response = client.post(f"{WORKOUTS}/generate", json={}, headers=bearer(token))
    assert response.status_code == 404
    assert client.get(WORKOUTS, headers=bearer(token)).status_code == 404


def test_a_beginner_without_equipment_gets_a_bodyweight_plan(
    client: TestClient, guest: str
) -> None:
    plan = generate(client, guest)

    assert (plan["split_type"], plan["days_per_week"], plan["session_duration_min"]) == (
        "beginner",
        3,
        45,
    )
    assert (plan["name"], plan["fitness_goal"], plan["experience"]) == (
        "Beginner full body, 3 days a week",
        "weight_gain",
        "beginner",
    )
    assert plan["equipment"] == []
    assert [day["suggested_weekday"] for day in plan["days"]] == [0, 2, 4]
    for day in plan["days"]:
        assert 3 <= len(day["exercises"]) <= 8
        assert day["estimated_minutes"] <= 45
        assert day["title"].startswith("Beginner full body ")
    for exercise in exercises_of(plan):
        assert (exercise["needs"], exercise["difficulty"]) == ([], "beginner")
        assert exercise["steps"] and all(step.endswith(".") for step in exercise["steps"])
    first = plan["days"][0]["exercises"][0]
    assert (first["sets"], first["reps_min"], first["reps_max"], first["rest_seconds"]) == (
        3,
        8,
        12,
        90,
    )
    assert first["unit"] == "reps"
    assert plan["cautions"] == [workout_service.GENERAL_CAUTION]
    assert plan["profile_changed"] is False
    assert client.get(WORKOUTS, headers=bearer(guest)).json() == plan


def test_the_plan_uses_only_the_equipment_given(client: TestClient, seeded: None) -> None:
    token = with_profile(client)  # intermediate, weight loss, 4 days
    gym = generate(client, token, equipment=GYM, session_duration_min=60)
    assert (gym["split_type"], gym["days_per_week"]) == ("upper_lower", 4)
    assert [day["focus"] for day in gym["days"]] == ["upper", "lower", "upper", "lower"]
    assert any(e["equipment"] == "barbell" for e in exercises_of(gym))

    dumbbells = generate(client, token, equipment=["dumbbell", "bodyweight", "dumbbell"])
    assert dumbbells["equipment"] == ["dumbbell"]
    for exercise in exercises_of(dumbbells):
        assert set(exercise["needs"]) <= {"dumbbell"}, exercise["name"]


def test_a_chosen_split_and_days(client: TestClient, seeded: None) -> None:
    token = with_profile(client, workout_experience="advanced", fitness_goal="muscle_building")
    plan = generate(
        client,
        token,
        split="push_pull_legs",
        days_per_week=6,
        equipment=GYM,
        session_duration_min=75,
    )
    assert [day["title"].split(":")[0] for day in plan["days"]] == [
        "Push A",
        "Pull A",
        "Legs A",
        "Push B",
        "Pull B",
        "Legs B",
    ]
    squat = plan["days"][2]["exercises"][0]
    assert (squat["exercise"]["name"], squat["sets"], squat["reps_min"], squat["reps_max"]) == (
        "Barbell back squat",
        4,
        6,
        10,
    )

    response = client.post(
        f"{WORKOUTS}/generate",
        json={"split": "push_pull_legs", "days_per_week": 4},
        headers=bearer(token),
    )
    assert response.status_code == 422
    message = "Push/Pull/Legs works with 3, 5 or 6 days a week. Choose another split for 4 days."
    assert response.json()["error"]["message"] == message
    assert field_errors(response) == {"body.split": message}


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"days_per_week": 0}, "body.days_per_week"),
        ({"days_per_week": 7}, "body.days_per_week"),
        ({"session_duration_min": 10}, "body.session_duration_min"),
        ({"session_duration_min": 181}, "body.session_duration_min"),
        ({"equipment": ["rowing_machine"]}, "body.equipment.0"),
        ({"split": "bro_split"}, "body.split"),
        ({"goal": "strength"}, "body.goal"),
    ],
)
def test_generation_validation(
    client: TestClient, guest: str, body: dict[str, Any], field: str
) -> None:
    response = client.post(f"{WORKOUTS}/generate", json=body, headers=bearer(guest))
    assert response.status_code == 422
    assert any(key.startswith(field) for key in field_errors(response)), field_errors(response)


def test_no_workout_days_in_the_profile_means_three(client: TestClient, seeded: None) -> None:
    token = with_profile(client, workout_days_per_week=0)
    assert generate(client, token)["days_per_week"] == 3


def test_health_details_keep_exercises_simple_and_add_safety_notes(
    client: TestClient, seeded: None
) -> None:
    token = with_profile(client, workout_experience="advanced", has_medical_condition=True, age=17)
    plan = generate(client, token, equipment=GYM)
    assert plan["notes"][0] == workout_service.BEGINNER_CAP_NOTE
    assert all(e["difficulty"] == "beginner" for e in exercises_of(plan))
    assert plan["cautions"] == [
        workout_service.GENERAL_CAUTION,
        workout_service.MEDICAL_CAUTION,
        workout_service.UNDER_18_CAUTION,
    ]


def test_missing_equipment_is_noted(client: TestClient, guest: str) -> None:
    plan = generate(client, guest, session_duration_min=60)
    assert plan["notes"] == [
        "No overhead press exercise fits your equipment, so the plan leaves it out. "
        "Dumbbells, gym machines or a resistance band would add one."
    ]


def test_a_profile_change_is_flagged(client: TestClient, guest: str) -> None:
    generate(client, guest)
    profile = client.get("/api/v1/profile", headers=bearer(guest)).json()
    body = {
        **{key: profile[key] for key in VALID_PROFILE if key in profile},
        "workout_experience": "intermediate",
        "preferred_food_ids": [],
        "disliked_food_ids": [],
    }
    response = client.put("/api/v1/profile", json=body, headers=bearer(guest))
    assert response.status_code == 200, response.text
    assert client.get(WORKOUTS, headers=bearer(guest)).json()["profile_changed"] is True


# --- Completed workouts --------------------------------------------------------------------


def complete(client: TestClient, token: str, day_id: int, day: str, **extra: Any):  # noqa: ANN201
    return client.post(
        f"{WORKOUTS}/complete",
        json={"plan_day_id": day_id, "session_date": day, **extra},
        headers=bearer(token),
    )


def test_marking_days_as_done(client: TestClient, guest: str) -> None:
    plan = generate(client, guest)
    first, second = plan["days"][0], plan["days"][1]

    response = complete(client, guest, first["id"], "2025-06-02", duration_min=40, notes=" ok ")
    assert response.status_code == 201, response.text
    done = response.json()
    assert (done["title"], done["session_date"], done["duration_min"], done["notes"]) == (
        first["title"],
        "2025-06-02",
        40,
        "ok",
    )
    assert done["workout_plan_id"] == plan["id"]
    again = complete(client, guest, first["id"], "2025-06-02")
    assert again.status_code == 409
    assert again.json()["error"]["message"] == workout_service.ALREADY_DONE
    assert complete(client, guest, first["id"], "2025-06-04").status_code == 201
    assert complete(client, guest, second["id"], "2025-06-02").status_code == 201

    week = client.get(
        f"{WORKOUTS}/sessions",
        params={"start": "2025-06-02", "end": "2025-06-08"},
        headers=bearer(guest),
    ).json()
    assert week["total"] == 3
    assert [row["session_date"] for row in week["items"]] == [
        "2025-06-04",
        "2025-06-02",
        "2025-06-02",
    ]

    assert (
        client.delete(f"{WORKOUTS}/sessions/{done['id']}", headers=bearer(guest)).status_code == 204
    )
    assert complete(client, guest, first["id"], "2025-06-02").status_code == 201


def test_completed_workouts_outlive_their_plan(client: TestClient, guest: str) -> None:
    old = generate(client, guest)
    complete(client, guest, old["days"][0]["id"], "2025-06-02")

    generate(client, guest, equipment=["dumbbell"])
    assert client.get(WORKOUTS, headers=bearer(guest)).json()["equipment"] == ["dumbbell"]
    kept = client.get(
        f"{WORKOUTS}/sessions",
        params={"start": "2025-06-01", "end": "2025-06-30"},
        headers=bearer(guest),
    ).json()["items"]
    assert [(row["title"], row["plan_day_id"], row["workout_plan_id"]) for row in kept] == [
        (old["days"][0]["title"], None, None)
    ]


def test_completion_dates_and_ranges_are_checked(client: TestClient, guest: str) -> None:
    day = generate(client, guest)["days"][0]["id"]
    later = (datetime.now(UTC).date() + timedelta(days=2)).isoformat()
    response = complete(client, guest, day, later)
    assert response.status_code == 422
    assert field_errors(response) == {"body.session_date": "The date cannot be in the future"}
    for start, end in (("2025-06-10", "2025-06-01"), ("2024-01-01", "2025-06-01")):
        response = client.get(
            f"{WORKOUTS}/sessions", params={"start": start, "end": end}, headers=bearer(guest)
        )
        assert response.status_code == 422


def test_another_users_plan_and_workouts_stay_private(client: TestClient, guest: str) -> None:
    plan = generate(client, guest)
    done = complete(client, guest, plan["days"][0]["id"], "2025-06-02").json()
    other = with_profile(client, email="other@example.com")

    assert client.get(WORKOUTS, headers=bearer(other)).status_code == 404
    assert complete(client, other, plan["days"][0]["id"], "2025-06-03").status_code == 404
    listed = client.get(
        f"{WORKOUTS}/sessions",
        params={"start": "2025-06-01", "end": "2025-06-30"},
        headers=bearer(other),
    ).json()
    assert listed["total"] == 0
    assert (
        client.delete(f"{WORKOUTS}/sessions/{done['id']}", headers=bearer(other)).status_code == 404
    )
    # Making a plan does not touch anyone else's.
    generate(client, other)
    assert client.get(WORKOUTS, headers=bearer(guest)).json()["id"] == plan["id"]


# --- The exercise library ------------------------------------------------------------------


def test_the_library_lists_and_filters_exercises(client: TestClient, guest: str) -> None:
    every = client.get(f"{WORKOUTS}/exercises", headers=bearer(guest)).json()
    assert every["total"] == len(library.EXERCISES)
    names = [row["name"] for row in every["items"]]
    assert names == sorted(names)

    def query(**params: Any) -> list[dict[str, Any]]:
        response = client.get(f"{WORKOUTS}/exercises", params=params, headers=bearer(guest))
        assert response.status_code == 200, response.text
        return response.json()["items"]

    assert {row["primary_muscle"] for row in query(muscle="biceps")} == {"biceps"}
    bodyweight = query(equipment="bodyweight")
    assert bodyweight and all(row["needs"] == [] for row in bodyweight)
    with_dumbbells = query(equipment=["dumbbell"])
    assert all(set(row["needs"]) <= {"dumbbell"} for row in with_dumbbells)
    assert len(with_dumbbells) > len(bodyweight)
    assert [row["name"] for row in query(q="PULL-UP")] == [
        "Assisted pull-up machine",
        "Band-assisted pull-up",
        "Negative pull-up",
        "Pull-up",
    ]
    assert {row["difficulty"] for row in query(difficulty="advanced")} == {"advanced"}

    bench = next(row for row in every["items"] if row["slug"] == "dumbbell-bench-press")
    assert (bench["equipment"], bench["needs"]) == ("dumbbell", ["bench", "dumbbell"])
    one = client.get(f"{WORKOUTS}/exercises/{bench['id']}", headers=bearer(guest)).json()
    assert one == bench
    assert client.get(f"{WORKOUTS}/exercises/999999", headers=bearer(guest)).status_code == 404
    assert client.get(f"{WORKOUTS}/exercises").status_code == 401


def test_the_seed_is_idempotent_and_retires_removed_exercises(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = seed_exercises(db_session)
    assert (first.created, first.updated) == (len(library.EXERCISES), 0)
    second = seed_exercises(db_session)
    assert (second.created, second.updated, second.unchanged) == (0, 0, len(library.EXERCISES))

    plank = library.EXERCISES_BY_SLUG["plank"]
    changed = tuple(spec for spec in library.EXERCISES if spec.slug not in ("plank", "burpee")) + (
        replace(plank, tip="Breathe steadily.", needs=frozenset({Equipment.BENCH})),
    )
    monkeypatch.setattr(seed_module, "EXERCISES", changed)
    third = seed_exercises(db_session)
    assert (third.updated, third.deactivated) == (1, 1)
    updated = db_session.scalar(select(Exercise).where(Exercise.slug == "plank"))
    assert updated is not None and updated.tips == "Breathe steadily."
    assert [row.equipment for row in updated.needs] == [Equipment.BENCH]
    retired = db_session.scalar(select(Exercise).where(Exercise.slug == "burpee"))
    assert retired is not None and retired.is_active is False
