"""Diet plans: generation, editing, saving, history and data isolation."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1 import diet as diet_routes
from app.core.enums import DIET_RANK, DietPreference
from app.core.rate_limit import Limit
from app.data.meals.templates import PANEER, MealTemplate, item
from app.database.seed_foods import seed_foods
from app.models import FoodItem
from app.services import diet_service
from app.tests.integration.helpers import (
    VALID_PROFILE,
    bearer,
    field_errors,
    register,
    start_guest,
)

DIET = "/api/v1/diet"
MEAL_ORDER = ["breakfast", "mid_morning_snack", "lunch", "evening_snack", "dinner"]


@pytest.fixture
def seeded(db_session: Session) -> None:
    seed_foods(db_session)


@pytest.fixture
def guest(client: TestClient, seeded: None) -> str:
    """A guest with the sample profile: vegetarian, ₹150 a day, five meals."""
    return start_guest(client)


def with_profile(client: TestClient, email: str = "asha@example.com", **changes: Any) -> str:
    token = register(client, email=email)
    response = client.put(
        "/api/v1/profile", json={**VALID_PROFILE, **changes}, headers=bearer(token)
    )
    assert response.status_code == 200, response.text
    return token


def generate(client: TestClient, token: str, seed: int | None = 1) -> dict[str, Any]:
    body = None if seed is None else {"seed": seed}
    response = client.post(f"{DIET}/generate", json=body, headers=bearer(token))
    assert response.status_code == 201, response.text
    return response.json()


def items(plan: dict[str, Any]) -> list[dict[str, Any]]:
    return [row for meal in plan["meals"] for row in meal["items"]]


def update_body(plan: dict[str, Any], **changes: Any) -> dict[str, Any]:
    body = {
        "name": plan["name"],
        "status": plan["status"],
        "is_active": plan["is_active"],
        "meals": [
            {
                "meal_type": meal["meal_type"],
                "items": [
                    {"food_id": row["food"]["id"], "quantity_g": row["quantity_g"]}
                    for row in meal["items"]
                ],
            }
            for meal in plan["meals"]
        ],
    }
    body.update(changes)
    return body


def food_id(db: Session, slug: str) -> int:
    found = db.scalar(select(FoodItem.id).where(FoodItem.slug == slug))
    assert found is not None
    return found


# --- Generation ----------------------------------------------------------------------------


def test_generation_needs_sign_in_and_a_profile(client: TestClient, seeded: None) -> None:
    assert client.post(f"{DIET}/generate").status_code == 401
    token = register(client)
    response = client.post(f"{DIET}/generate", headers=bearer(token))
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_generated_plan_meets_the_targets_with_foods_the_user_eats(
    client: TestClient, guest: str
) -> None:
    analysis = client.get("/api/v1/calculator/body-analysis", headers=bearer(guest)).json()

    plan = generate(client, guest)

    assert (plan["status"], plan["is_active"]) == ("draft", False)
    assert [meal["meal_type"] for meal in plan["meals"]] == MEAL_ORDER
    targets = plan["targets"]
    assert targets["kcal"] == analysis["calorie_target_kcal"]
    assert targets["protein_g"] == analysis["macros"]["protein_g"]
    assert (targets["daily_budget_inr"], targets["diet_preference"]) == (150, "vegetarian")
    assert plan["totals"]["kcal"] == pytest.approx(targets["kcal"], rel=0.05)
    assert plan["totals"]["protein_g"] >= 0.95 * targets["protein_g"]
    assert plan["cost"]["total_inr"] <= 150
    assert plan["cost"]["is_estimate"] is True
    assert {w["code"] for w in plan["warnings"]} <= {"fibre_short"}
    for row in items(plan):
        food = row["food"]
        assert DIET_RANK[DietPreference(food["diet_class"])] <= DIET_RANK[DietPreference.VEGETARIAN]
        assert row["quantity_g"] > 0 and row["warnings"] == []
        # Nutrients are the food's composition per 100 g multiplied by the grams.
        expected = food["per_100g"]["kcal"] * row["quantity_g"] / 100
        assert row["nutrients"]["kcal"] == pytest.approx(expected, abs=0.06)
    for meal in plan["meals"]:
        assert meal["totals"]["kcal"] == pytest.approx(
            sum(row["nutrients"]["kcal"] for row in meal["items"]), abs=0.2
        )


def test_the_same_seed_gives_the_same_plan_and_new_seeds_vary(
    client: TestClient, guest: str
) -> None:
    def foods(plan: dict[str, Any]) -> list[tuple[int, float]]:
        return [(row["food"]["id"], row["quantity_g"]) for row in items(plan)]

    first = generate(client, guest, seed=11)
    assert foods(generate(client, guest, seed=11)) == foods(first)
    meals = {
        tuple(meal["name"] for meal in generate(client, guest, seed=s)["meals"]) for s in range(5)
    }
    assert len(meals) > 1
    assert generate(client, guest, seed=None)["generation_seed"] is not None


def test_allergies_dislikes_and_diet_are_respected(
    client: TestClient, seeded: None, db_session: Session
) -> None:
    toor = food_id(db_session, "dish-toor-dal-boiled")
    token = with_profile(
        client,
        diet_preference="vegan",
        allergies=["soy", "peanut", "gluten"],
        disliked_food_ids=[toor],
    )

    for seed in range(4):
        plan = generate(client, token, seed=seed)
        for row in items(plan):
            food = row["food"]
            assert food["diet_class"] == "vegan", food["name"]
            assert not set(food["allergens"]) & {"soy", "peanut", "gluten", "milk"}, food["name"]
            assert food["id"] != toor


def test_meals_per_day_sets_the_meals(client: TestClient, seeded: None) -> None:
    token = with_profile(client, meals_per_day=3)
    plan = generate(client, token)
    assert [meal["meal_type"] for meal in plan["meals"]] == ["breakfast", "lunch", "dinner"]
    shares = [meal["target_kcal"] / plan["targets"]["kcal"] for meal in plan["meals"]]
    assert shares == pytest.approx([0.3, 0.4, 0.3])


def test_a_meal_with_no_possible_template_is_explained(
    client: TestClient, seeded: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    only_paneer = MealTemplate(
        "paneer-only",
        "Paneer",
        frozenset(diet_service.MEAL_LABELS),
        (item(PANEER, 100, 50, 200, 25),),
    )
    monkeypatch.setattr(diet_service, "TEMPLATES", (only_paneer,))
    token = with_profile(client, diet_preference="vegan")

    response = client.post(f"{DIET}/generate", json={"seed": 1}, headers=bearer(token))

    assert response.status_code == 422
    assert "could not build a breakfast" in response.json()["error"]["message"]


def test_generation_is_rate_limited(
    client: TestClient, guest: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(diet_routes, "GENERATIONS_PER_USER", Limit(2, 600))
    generate(client, guest)
    generate(client, guest)
    response = client.post(f"{DIET}/generate", headers=bearer(guest))
    assert response.status_code == 429
    assert int(response.headers["Retry-After"]) > 0


# --- Reading, history and the current plan -------------------------------------------------


def test_a_new_plan_replaces_the_unsaved_one_and_keeps_saved_ones(
    client: TestClient, guest: str
) -> None:
    assert client.get(f"{DIET}/current", headers=bearer(guest)).status_code == 404
    first = generate(client, guest)
    saved = client.put(
        f"{DIET}/{first['id']}",
        json=update_body(first, status="saved", is_active=True),
        headers=bearer(guest),
    ).json()
    draft = generate(client, guest, seed=2)
    replaced = generate(client, guest, seed=3)

    assert client.get(f"{DIET}/{draft['id']}", headers=bearer(guest)).status_code == 404
    history = client.get(f"{DIET}/history", headers=bearer(guest)).json()
    assert [plan["id"] for plan in history["items"]] == [replaced["id"], saved["id"]]
    assert history["total"] == 2
    summary = history["items"][1]
    assert (summary["status"], summary["is_active"], summary["meal_count"]) == ("saved", True, 5)
    assert summary["cost_inr"] == saved["cost"]["total_inr"]

    # The unsaved plan is the one being worked on; deleting it brings back the saved one.
    assert client.get(f"{DIET}/current", headers=bearer(guest)).json()["id"] == replaced["id"]
    followed = client.get(f"{DIET}/current", params={"saved": True}, headers=bearer(guest))
    assert followed.json()["id"] == saved["id"]
    assert client.delete(f"{DIET}/{replaced['id']}", headers=bearer(guest)).status_code == 204
    assert client.get(f"{DIET}/current", headers=bearer(guest)).json()["id"] == saved["id"]


def test_history_pages(client: TestClient, guest: str) -> None:
    for seed in range(3):
        plan = generate(client, guest, seed=seed)
        client.put(
            f"{DIET}/{plan['id']}", json=update_body(plan, status="saved"), headers=bearer(guest)
        )
    page = client.get(f"{DIET}/history", params={"limit": 2, "offset": 2}, headers=bearer(guest))
    assert page.json()["total"] == 3
    assert len(page.json()["items"]) == 1


def test_a_profile_change_marks_the_plan_outdated(client: TestClient, seeded: None) -> None:
    token = with_profile(client)
    plan = generate(client, token)
    assert plan["targets_outdated"] is False

    client.put(
        "/api/v1/profile", json={**VALID_PROFILE, "daily_budget_inr": 300}, headers=bearer(token)
    )

    again = client.get(f"{DIET}/{plan['id']}", headers=bearer(token)).json()
    assert again["targets_outdated"] is True
    assert "targets_outdated" in {w["code"] for w in again["warnings"]}
    assert again["targets"]["daily_budget_inr"] == 200  # the snapshot does not change


# --- Editing -------------------------------------------------------------------------------


def test_adjusting_quantities_recalculates_the_plan(client: TestClient, guest: str) -> None:
    plan = generate(client, guest)
    body = update_body(plan, name="My weekday plan")
    first = body["meals"][2]["items"][0]
    first["quantity_g"] += 50

    response = client.put(f"{DIET}/{plan['id']}", json=body, headers=bearer(guest))

    assert response.status_code == 200, response.text
    updated = response.json()
    assert updated["name"] == "My weekday plan"
    row = updated["meals"][2]["items"][0]
    assert row["quantity_g"] == first["quantity_g"]
    extra = row["food"]["per_100g"]["kcal"] * 50 / 100
    assert updated["totals"]["kcal"] == pytest.approx(plan["totals"]["kcal"] + extra, abs=0.5)


def test_one_current_plan_at_a_time(client: TestClient, guest: str) -> None:
    first = generate(client, guest, seed=1)
    client.put(
        f"{DIET}/{first['id']}",
        json=update_body(first, status="saved", is_active=True),
        headers=bearer(guest),
    )
    second = generate(client, guest, seed=2)

    response = client.put(
        f"{DIET}/{second['id']}",
        json=update_body(second, status="saved", is_active=True),
        headers=bearer(guest),
    )

    assert response.json()["is_active"] is True
    assert client.get(f"{DIET}/{first['id']}", headers=bearer(guest)).json()["is_active"] is False


@pytest.mark.parametrize(
    ("change", "field"),
    [
        (lambda b: b.update(status="draft", is_active=True), "body.is_active"),
        (lambda b: b["meals"].pop(), "body.meals"),
        (lambda b: b["meals"].append(dict(b["meals"][0])), "body.meals"),
        (
            lambda b: b["meals"][0]["items"][0].update(quantity_g=0),
            "body.meals.0.items.0.quantity_g",
        ),
        (
            lambda b: b["meals"][0]["items"][0].update(food_id=999999),
            "body.meals.0.items.0.food_id",
        ),
        (lambda b: b["meals"][0].update(items=[]), "body.meals.0.items"),
        (lambda b: b.update(name=" "), "body.name"),
    ],
)
def test_update_validation(client: TestClient, guest: str, change: Any, field: str) -> None:
    plan = generate(client, guest)
    body = update_body(plan)
    change(body)

    response = client.put(f"{DIET}/{plan['id']}", json=body, headers=bearer(guest))

    assert response.status_code == 422
    assert field in field_errors(response), field_errors(response)


def test_saved_plans_are_limited(
    client: TestClient, guest: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(diet_service, "MAX_SAVED_PLANS", 1)
    first = generate(client, guest, seed=1)
    client.put(
        f"{DIET}/{first['id']}", json=update_body(first, status="saved"), headers=bearer(guest)
    )
    second = generate(client, guest, seed=2)

    response = client.put(
        f"{DIET}/{second['id']}", json=update_body(second, status="saved"), headers=bearer(guest)
    )

    assert response.status_code == 409


def test_edited_plans_flag_foods_the_user_should_not_eat(
    client: TestClient, seeded: None, db_session: Session
) -> None:
    token = with_profile(client, allergies=["milk"])  # eggetarian
    plan = generate(client, token)
    for row in items(plan):
        assert "milk" not in row["food"]["allergens"]

    body = update_body(plan)
    paneer, chicken = food_id(db_session, "ifct-l003"), food_id(db_session, "ifct-n003")
    body["meals"][0]["items"] += [
        {"food_id": paneer, "quantity_g": 50},
        {"food_id": chicken, "quantity_g": 100},
    ]
    updated = client.put(f"{DIET}/{plan['id']}", json=body, headers=bearer(token)).json()

    added = {row["food"]["id"]: row["warnings"] for row in updated["meals"][0]["items"]}
    assert added[paneer] == ["Contains milk, one of your allergies."]
    assert added[chicken] == ["Not part of your eggetarian diet."]


def test_a_deleted_custom_food_stays_in_the_plan_with_a_note(
    client: TestClient, guest: str
) -> None:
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
    plan = generate(client, guest)
    body = update_body(plan)
    body["meals"][1]["items"].append({"food_id": custom["id"], "quantity_g": 40})
    client.put(f"{DIET}/{plan['id']}", json=body, headers=bearer(guest))

    assert (
        client.delete(f"/api/v1/foods/custom/{custom['id']}", headers=bearer(guest)).status_code
        == 204
    )

    after = client.get(f"{DIET}/{plan['id']}", headers=bearer(guest)).json()
    row = next(r for r in after["meals"][1]["items"] if r["food"]["id"] == custom["id"])
    assert row["warnings"] == ["This food is no longer in the food list."]
    assert row["cost_inr"] is None
    assert custom["id"] in after["cost"]["unpriced_food_ids"]
    # It can still be kept when the plan is saved again.
    response = client.put(f"{DIET}/{plan['id']}", json=update_body(after), headers=bearer(guest))
    assert response.status_code == 200


# --- Data isolation ------------------------------------------------------------------------


def test_another_users_plans_do_not_exist_for_you(client: TestClient, guest: str) -> None:
    plan = generate(client, guest)
    other = with_profile(client, email="ravi@example.com")
    headers = bearer(other)
    custom = client.post(
        "/api/v1/foods/custom",
        json={
            "name": "Ravi's bar",
            "category_slug": "packaged",
            "diet_class": "vegan",
            "serving_size_g": 40,
            "per_100g": {"protein_g": 10, "carbs_g": 60, "fat_g": 10, "kcal": 370},
        },
        headers=headers,
    ).json()

    assert client.get(f"{DIET}/{plan['id']}", headers=headers).status_code == 404
    assert (
        client.put(f"{DIET}/{plan['id']}", json=update_body(plan), headers=headers).status_code
        == 404
    )
    assert client.delete(f"{DIET}/{plan['id']}", headers=headers).status_code == 404
    assert client.get(f"{DIET}/current", headers=headers).status_code == 404
    assert client.get(f"{DIET}/history", headers=headers).json()["total"] == 0

    # The owner cannot add another user's custom food either.
    body = update_body(plan)
    body["meals"][0]["items"].append({"food_id": custom["id"], "quantity_g": 40})
    response = client.put(f"{DIET}/{plan['id']}", json=body, headers=bearer(guest))
    assert response.status_code == 422
    index = len(body["meals"][0]["items"]) - 1
    assert f"body.meals.0.items.{index}.food_id" in field_errors(response)
    assert client.get(f"{DIET}/{plan['id']}", headers=bearer(guest)).status_code == 200
