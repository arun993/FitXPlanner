"""The food diary: logging foods with a nutrient snapshot, the day against the targets, edits,
adding meals from the saved plan, daily summaries, limits and data isolation."""

from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.seed_foods import seed_foods
from app.models import FoodItem
from app.services import diary_service
from app.tests.integration.helpers import (
    VALID_PROFILE,
    bearer,
    field_errors,
    register,
    start_guest,
)

DIARY = "/api/v1/diary"
DAY = "2025-06-25"


@pytest.fixture
def seeded(db_session: Session) -> None:
    seed_foods(db_session)


@pytest.fixture
def guest(client: TestClient, seeded: None) -> str:
    return start_guest(client)  # vegetarian, five meals a day


def food(db: Session, slug: str) -> FoodItem:
    found = db.scalar(select(FoodItem).where(FoodItem.slug == slug))
    assert found is not None
    return found


def with_profile(client: TestClient, email: str = "asha@example.com", **changes: Any) -> str:
    token = register(client, email=email)
    response = client.put(
        "/api/v1/profile", json={**VALID_PROFILE, **changes}, headers=bearer(token)
    )
    assert response.status_code == 200, response.text
    return token


def log(
    client: TestClient,
    token: str,
    food_id: int,
    grams: float,
    meal: str = "lunch",
    day: str = DAY,
) -> dict[str, Any]:
    response = client.post(
        DIARY,
        json={"entry_date": day, "meal_type": meal, "food_id": food_id, "quantity_g": grams},
        headers=bearer(token),
    )
    assert response.status_code == 201, response.text
    return response.json()


def read_day(client: TestClient, token: str, day: str = DAY) -> dict[str, Any]:
    response = client.get(DIARY, params={"date": day}, headers=bearer(token))
    assert response.status_code == 200, response.text
    return response.json()


def meal(day: dict[str, Any], meal_type: str) -> dict[str, Any]:
    return next(row for row in day["meals"] if row["meal_type"] == meal_type)


# --- Logging -------------------------------------------------------------------------------


def test_the_diary_needs_sign_in(client: TestClient) -> None:
    assert client.get(DIARY, params={"date": DAY}).status_code == 401
    assert client.post(DIARY, json={}).status_code == 401


def test_a_logged_food_is_its_values_per_100_g_times_the_grams(
    client: TestClient, guest: str, db_session: Session
) -> None:
    paneer = food(db_session, "ifct-l003")
    entry = log(client, guest, paneer.id, 150, meal="dinner")

    assert (entry["entry_date"], entry["meal_type"], entry["quantity_g"]) == (DAY, "dinner", 150)
    assert entry["food"]["name"] == paneer.name
    expected = {
        "kcal": paneer.kcal_per_100g * 1.5,
        "protein_g": paneer.protein_per_100g * 1.5,
        "carbs_g": paneer.carbs_per_100g * 1.5,
        "fat_g": paneer.fat_per_100g * 1.5,
        "fibre_g": paneer.fibre_per_100g * 1.5,
    }
    assert entry["nutrients"] == pytest.approx(expected, abs=0.051)
    assert entry["warnings"] == []


def test_the_day_shows_each_meal_its_totals_and_what_is_left(
    client: TestClient, guest: str, db_session: Session
) -> None:
    rice, dal = food(db_session, "dish-rice-white-cooked"), food(db_session, "dish-toor-dal-boiled")
    first = log(client, guest, rice.id, 200, meal="lunch")
    second = log(client, guest, dal.id, 40, meal="lunch")
    third = log(client, guest, rice.id, 100, meal="dinner")
    log(client, guest, rice.id, 100, day="2025-06-24")  # another day

    day = read_day(client, guest)
    analysis = client.get("/api/v1/calculator/body-analysis", headers=bearer(guest)).json()
    assert day["targets"] == {
        "kcal": analysis["calorie_target_kcal"],
        "protein_g": analysis["macros"]["protein_g"],
        "carbs_g": analysis["macros"]["carbs_g"],
        "fat_g": analysis["macros"]["fat_g"],
        "fibre_g": analysis["macros"]["fibre_g"],
    }
    # The guest eats five meals a day: every one is listed, in the order of the day.
    assert [row["meal_type"] for row in day["meals"]] == [
        "breakfast",
        "mid_morning_snack",
        "lunch",
        "evening_snack",
        "dinner",
    ]
    lunch = meal(day, "lunch")
    assert [row["id"] for row in lunch["entries"]] == [first["id"], second["id"]]
    assert lunch["totals"]["kcal"] == pytest.approx(
        first["nutrients"]["kcal"] + second["nutrients"]["kcal"], abs=0.1
    )
    kcal = sum(row["nutrients"]["kcal"] for row in (first, second, third))
    assert day["totals"]["kcal"] == pytest.approx(kcal, abs=0.1)
    assert day["remaining_kcal"] == pytest.approx(day["targets"]["kcal"] - kcal, abs=0.1)
    assert day["entry_count"] == 3
    assert meal(day, "breakfast")["entries"] == []


def test_a_meal_outside_the_profile_is_shown_when_it_has_entries(
    client: TestClient, seeded: None, db_session: Session
) -> None:
    token = with_profile(client, meals_per_day=3)
    assert [row["meal_type"] for row in read_day(client, token)["meals"]] == [
        "breakfast",
        "lunch",
        "dinner",
    ]
    log(client, token, food(db_session, "ifct-e012").id, 120, meal="evening_snack")
    assert [row["meal_type"] for row in read_day(client, token)["meals"]] == [
        "breakfast",
        "lunch",
        "evening_snack",
        "dinner",
    ]


def test_allergies_and_diet_are_flagged_but_logging_is_allowed(
    client: TestClient, seeded: None, db_session: Session
) -> None:
    token = with_profile(client, allergies=["milk"])  # eggetarian
    paneer = log(client, token, food(db_session, "ifct-l003").id, 100)
    chicken = log(client, token, food(db_session, "ifct-n003").id, 100)

    assert paneer["warnings"] == ["Contains milk, one of your allergies."]
    assert chicken["warnings"] == ["Not part of your eggetarian diet."]
    assert [row["warnings"] for row in meal(read_day(client, token), "lunch")["entries"]] == [
        paneer["warnings"],
        chicken["warnings"],
    ]


# --- Dates and validation ------------------------------------------------------------------


def test_dates_are_the_users_local_dates(
    client: TestClient, guest: str, db_session: Session
) -> None:
    rice = food(db_session, "dish-rice-white-cooked").id
    # Time zones run ahead of UTC, so tomorrow in UTC is accepted; the day after is not.
    tomorrow = datetime.now(UTC).date() + timedelta(days=1)
    log(client, guest, rice, 100, day=tomorrow.isoformat())

    for day, message in (
        (tomorrow + timedelta(days=1), "The date cannot be in the future"),
        (date(1999, 12, 31), "Use a date in 2000 or later"),
    ):
        response = client.post(
            DIARY,
            json={
                "entry_date": day.isoformat(),
                "meal_type": "lunch",
                "food_id": rice,
                "quantity_g": 100,
            },
            headers=bearer(guest),
        )
        assert response.status_code == 422
        assert field_errors(response) == {"body.entry_date": message}


@pytest.mark.parametrize(
    ("change", "field"),
    [
        ({"quantity_g": 0}, "body.quantity_g"),
        ({"quantity_g": 5001}, "body.quantity_g"),
        ({"meal_type": "brunch"}, "body.meal_type"),
        ({"food_id": 0}, "body.food_id"),
        ({"extra": 1}, "body.extra"),
    ],
)
def test_entry_validation(
    client: TestClient, guest: str, db_session: Session, change: dict[str, Any], field: str
) -> None:
    body = {
        "entry_date": DAY,
        "meal_type": "lunch",
        "food_id": food(db_session, "ifct-l003").id,
        "quantity_g": 100,
        **change,
    }
    response = client.post(DIARY, json=body, headers=bearer(guest))
    assert response.status_code == 422
    assert field in field_errors(response)


def test_only_foods_you_can_see_can_be_logged(
    client: TestClient, seeded: None, db_session: Session
) -> None:
    owner = with_profile(client, email="owner@example.com")
    custom = client.post(
        "/api/v1/foods/custom",
        json={
            "name": "Homemade ladoo",
            "category_slug": "sugars",
            "diet_class": "vegetarian",
            "serving_size_g": 40,
            "per_100g": {"protein_g": 8, "carbs_g": 55, "fat_g": 25, "kcal": 477},
        },
        headers=bearer(owner),
    ).json()
    other = with_profile(client, email="other@example.com")

    response = client.post(
        DIARY,
        json={"entry_date": DAY, "meal_type": "lunch", "food_id": custom["id"], "quantity_g": 40},
        headers=bearer(other),
    )
    assert response.status_code == 422
    assert field_errors(response) == {"body.food_id": "Food not found"}
    assert log(client, owner, custom["id"], 40)["food"]["is_own"] is True


# --- Changing ------------------------------------------------------------------------------


def test_later_changes_to_a_custom_food_leave_past_entries_alone(
    client: TestClient, guest: str
) -> None:
    payload = {
        "name": "Homemade ladoo",
        "category_slug": "sugars",
        "diet_class": "vegetarian",
        "serving_size_g": 40,
        "per_100g": {"protein_g": 8, "carbs_g": 55, "fat_g": 25, "kcal": 477},
    }
    custom = client.post("/api/v1/foods/custom", json=payload, headers=bearer(guest)).json()
    entry = log(client, guest, custom["id"], 50)
    assert entry["nutrients"]["kcal"] == 238.5

    payload["per_100g"] = {"protein_g": 10, "carbs_g": 50, "fat_g": 20, "kcal": 420}
    response = client.put(
        f"/api/v1/foods/custom/{custom['id']}", json=payload, headers=bearer(guest)
    )
    assert response.status_code == 200, response.text
    assert meal(read_day(client, guest), "lunch")["entries"][0]["nutrients"]["kcal"] == 238.5

    # Changing the grams works the entry out again, from the food's values now.
    response = client.put(
        f"{DIARY}/{entry['id']}",
        json={"meal_type": "evening_snack", "quantity_g": 100},
        headers=bearer(guest),
    )
    assert response.status_code == 200, response.text
    changed = response.json()
    assert (changed["meal_type"], changed["quantity_g"]) == ("evening_snack", 100)
    assert changed["nutrients"]["kcal"] == 420
    day = read_day(client, guest)
    assert meal(day, "lunch")["entries"] == []
    assert [row["id"] for row in meal(day, "evening_snack")["entries"]] == [entry["id"]]


def test_a_deleted_custom_food_stays_in_the_diary(client: TestClient, guest: str) -> None:
    custom = client.post(
        "/api/v1/foods/custom",
        json={
            "name": "Homemade ladoo",
            "category_slug": "sugars",
            "diet_class": "vegetarian",
            "serving_size_g": 40,
            "per_100g": {"protein_g": 8, "carbs_g": 55, "fat_g": 25, "kcal": 477},
        },
        headers=bearer(guest),
    ).json()
    entry = log(client, guest, custom["id"], 40)
    client.delete(f"/api/v1/foods/custom/{custom['id']}", headers=bearer(guest))

    assert meal(read_day(client, guest), "lunch")["entries"][0]["id"] == entry["id"]
    response = client.put(
        f"{DIARY}/{entry['id']}",
        json={"meal_type": "lunch", "quantity_g": 80},
        headers=bearer(guest),
    )
    assert response.status_code == 200
    assert response.json()["nutrients"]["kcal"] == 381.6


def test_removing_an_entry(client: TestClient, guest: str, db_session: Session) -> None:
    entry = log(client, guest, food(db_session, "ifct-l003").id, 100)

    assert client.delete(f"{DIARY}/{entry['id']}", headers=bearer(guest)).status_code == 204
    assert read_day(client, guest)["entry_count"] == 0
    assert client.delete(f"{DIARY}/{entry['id']}", headers=bearer(guest)).status_code == 404


# --- Meals from the saved plan -------------------------------------------------------------


def save_plan(client: TestClient, token: str) -> dict[str, Any]:
    plan = client.post("/api/v1/diet/generate", json={"seed": 1}, headers=bearer(token)).json()
    body = {
        "name": plan["name"],
        "status": "saved",
        "is_active": True,
        "meals": [
            {
                "meal_type": row["meal_type"],
                "items": [
                    {"food_id": item["food"]["id"], "quantity_g": item["quantity_g"]}
                    for item in row["items"]
                ],
            }
            for row in plan["meals"]
        ],
    }
    response = client.put(f"/api/v1/diet/{plan['id']}", json=body, headers=bearer(token))
    assert response.status_code == 200, response.text
    return response.json()


def test_meals_of_the_saved_plan_can_be_logged(client: TestClient, guest: str) -> None:
    response = client.post(f"{DIARY}/copy-plan", json={"entry_date": DAY}, headers=bearer(guest))
    assert response.status_code == 404
    assert response.json()["error"]["message"] == diary_service.NO_SAVED_PLAN

    plan = save_plan(client, guest)
    lunch = next(row for row in plan["meals"] if row["meal_type"] == "lunch")
    response = client.post(
        f"{DIARY}/copy-plan",
        json={"entry_date": DAY, "meal_type": "lunch"},
        headers=bearer(guest),
    )
    assert response.status_code == 201, response.text
    copied = response.json()
    assert copied["added"] == len(lunch["items"])
    logged = meal(copied["day"], "lunch")
    assert [(row["food"]["id"], row["quantity_g"]) for row in logged["entries"]] == [
        (item["food"]["id"], item["quantity_g"]) for item in lunch["items"]
    ]
    assert logged["totals"]["kcal"] == pytest.approx(lunch["totals"]["kcal"], abs=0.5)

    # The whole plan, on another day.
    response = client.post(
        f"{DIARY}/copy-plan", json={"entry_date": "2025-06-26"}, headers=bearer(guest)
    )
    assert response.status_code == 201
    whole = response.json()
    assert whole["added"] == sum(len(row["items"]) for row in plan["meals"])
    assert whole["day"]["totals"]["kcal"] == pytest.approx(plan["totals"]["kcal"], abs=1)


def test_a_meal_the_plan_does_not_have_is_refused(client: TestClient, seeded: None) -> None:
    token = with_profile(client, meals_per_day=3)
    save_plan(client, token)
    response = client.post(
        f"{DIARY}/copy-plan",
        json={"entry_date": DAY, "meal_type": "evening_snack"},
        headers=bearer(token),
    )
    assert response.status_code == 422
    assert response.json()["error"]["message"] == "Your saved plan has no evening snack."


def test_an_unsaved_plan_is_not_logged(client: TestClient, guest: str) -> None:
    client.post("/api/v1/diet/generate", json={"seed": 1}, headers=bearer(guest))
    response = client.post(f"{DIARY}/copy-plan", json={"entry_date": DAY}, headers=bearer(guest))
    assert response.status_code == 404


# --- Summaries -----------------------------------------------------------------------------


def test_the_summary_lists_every_day_with_averages_over_logged_days(
    client: TestClient, guest: str, db_session: Session
) -> None:
    rice = food(db_session, "dish-rice-white-cooked")
    log(client, guest, rice.id, 100, day="2025-06-20")
    log(client, guest, rice.id, 300, day="2025-06-22")
    log(client, guest, rice.id, 100, day="2025-06-22", meal="dinner")
    log(client, guest, rice.id, 100, day="2025-06-27")  # outside the range

    response = client.get(
        f"{DIARY}/summary",
        params={"start": "2025-06-19", "end": "2025-06-25"},
        headers=bearer(guest),
    )
    assert response.status_code == 200, response.text
    summary = response.json()
    assert [row["date"] for row in summary["days"]] == [f"2025-06-{day}" for day in range(19, 26)]
    assert [row["entry_count"] for row in summary["days"]] == [0, 1, 0, 2, 0, 0, 0]
    kcal = rice.kcal_per_100g
    assert summary["days"][3]["totals"]["kcal"] == pytest.approx(4 * kcal, abs=0.2)
    assert summary["logged_days"] == 2
    assert summary["averages"]["kcal"] == pytest.approx(2.5 * kcal, abs=0.2)
    assert summary["targets"]["kcal"] > 0


@pytest.mark.parametrize(
    ("start", "end"), [("2025-06-25", "2025-06-24"), ("2026-01-01", "2026-04-03")]
)
def test_summary_ranges_are_checked(client: TestClient, guest: str, start: str, end: str) -> None:
    response = client.get(
        f"{DIARY}/summary", params={"start": start, "end": end}, headers=bearer(guest)
    )
    assert response.status_code == 422
    assert "query.end" in field_errors(response)


def test_an_empty_summary(client: TestClient, guest: str) -> None:
    summary = client.get(
        f"{DIARY}/summary", params={"start": DAY, "end": DAY}, headers=bearer(guest)
    ).json()
    assert (summary["logged_days"], summary["averages"], len(summary["days"])) == (0, None, 1)


# --- Limits and isolation ------------------------------------------------------------------


def test_a_day_holds_a_limited_number_of_entries(
    client: TestClient, guest: str, db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(diary_service, "MAX_ENTRIES_PER_DAY", 2)
    rice = food(db_session, "dish-rice-white-cooked").id
    log(client, guest, rice, 100)
    log(client, guest, rice, 100)
    response = client.post(
        DIARY,
        json={"entry_date": DAY, "meal_type": "lunch", "food_id": rice, "quantity_g": 100},
        headers=bearer(guest),
    )
    assert response.status_code == 409
    log(client, guest, rice, 100, day="2025-06-24")  # other days are not affected


def test_another_users_diary_stays_private(
    client: TestClient, guest: str, db_session: Session
) -> None:
    entry = log(client, guest, food(db_session, "ifct-l003").id, 100)
    other = with_profile(client, email="other@example.com")

    assert read_day(client, other)["entry_count"] == 0
    assert (
        client.get(
            f"{DIARY}/summary", params={"start": DAY, "end": DAY}, headers=bearer(other)
        ).json()["logged_days"]
        == 0
    )
    update = {"meal_type": "lunch", "quantity_g": 50}
    assert (
        client.put(f"{DIARY}/{entry['id']}", json=update, headers=bearer(other)).status_code == 404
    )
    assert client.delete(f"{DIARY}/{entry['id']}", headers=bearer(other)).status_code == 404
    assert read_day(client, guest)["entry_count"] == 1
