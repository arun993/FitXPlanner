"""Your prices, value-for-money ranking, cheaper swaps in new plans, and replacing a meal or
a food in a plan."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.data.meals import templates as t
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
PRICES = "/api/v1/prices"


@pytest.fixture
def seeded(db_session: Session) -> None:
    seed_foods(db_session)


@pytest.fixture
def guest(client: TestClient, seeded: None) -> str:
    return start_guest(client)  # vegetarian, ₹150 a day, five meals


def food_id(db: Session, slug: str) -> int:
    found = db.scalar(select(FoodItem.id).where(FoodItem.slug == slug))
    assert found is not None
    return found


def with_profile(client: TestClient, email: str = "asha@example.com", **changes: Any) -> str:
    token = register(client, email=email)
    response = client.put(
        "/api/v1/profile", json={**VALID_PROFILE, **changes}, headers=bearer(token)
    )
    assert response.status_code == 200, response.text
    return token


def generate(client: TestClient, token: str, seed: int = 1) -> dict[str, Any]:
    response = client.post(f"{DIET}/generate", json={"seed": seed}, headers=bearer(token))
    assert response.status_code == 201, response.text
    return response.json()


def items(plan: dict[str, Any]) -> list[dict[str, Any]]:
    return [row for meal in plan["meals"] for row in meal["items"]]


# --- Your prices ---------------------------------------------------------------------------


def test_your_price_replaces_the_estimate_everywhere(
    client: TestClient, guest: str, db_session: Session
) -> None:
    paneer = food_id(db_session, "ifct-l003")  # estimate ₹440 per kg
    response = client.put(
        f"{PRICES}/{paneer}",
        json={"price_inr": 300, "price_quantity_g": 1000},
        headers=bearer(guest),
    )
    assert response.status_code == 200, response.text
    saved = response.json()
    assert (saved["per_100g_inr"], saved["default"]["per_100g_inr"]) == (30, 44)

    detail = client.get(f"/api/v1/foods/{paneer}", headers=bearer(guest)).json()["cost"]
    assert (detail["basis"], detail["per_100g_inr"], detail["is_your_price"]) == (
        "Your price",
        30,
        True,
    )
    result = client.post(
        "/api/v1/calculator/food",
        json={"items": [{"food_id": paneer, "quantity_g": 200}]},
        headers=bearer(guest),
    ).json()
    assert result["items"][0]["cost"] == {"is_estimate": True, "inr": 60.0, "basis": "Your price"}
    listed = client.get(PRICES, headers=bearer(guest)).json()
    assert [row["food"]["id"] for row in listed] == [paneer]

    assert client.delete(f"{PRICES}/{paneer}", headers=bearer(guest)).status_code == 204
    detail = client.get(f"/api/v1/foods/{paneer}", headers=bearer(guest)).json()["cost"]
    assert (detail["per_100g_inr"], detail["is_your_price"]) == (44, False)
    assert client.delete(f"{PRICES}/{paneer}", headers=bearer(guest)).status_code == 404


def test_your_prices_change_the_cost_of_plans_and_dishes(
    client: TestClient, guest: str, db_session: Session
) -> None:
    plan = generate(client, guest)
    row = items(plan)[0]
    food = row["food"]
    # Price the food (or, for a dish, its raw ingredient) at ₹0.
    if food["kind"] == "recipe":
        detail = client.get(f"/api/v1/foods/{food['id']}", headers=bearer(guest)).json()
        target = detail["recipe"]["ingredients"][0]["food_id"]
    else:
        target = food["id"]
    client.put(
        f"{PRICES}/{target}", json={"price_inr": 0, "price_quantity_g": 1000}, headers=bearer(guest)
    )

    again = client.get(f"{DIET}/{plan['id']}", headers=bearer(guest)).json()

    assert items(again)[0]["cost_inr"] == 0
    assert again["cost"]["total_inr"] == pytest.approx(
        plan["cost"]["total_inr"] - row["cost_inr"], abs=0.02
    )


def test_prices_are_private_to_each_user(
    client: TestClient, guest: str, db_session: Session
) -> None:
    paneer = food_id(db_session, "ifct-l003")
    other = with_profile(client, email="ravi@example.com")
    client.put(
        f"{PRICES}/{paneer}", json={"price_inr": 1, "price_quantity_g": 1000}, headers=bearer(other)
    )

    mine = client.get(f"/api/v1/foods/{paneer}", headers=bearer(guest)).json()["cost"]
    assert mine["per_100g_inr"] == 44
    assert client.get(PRICES, headers=bearer(guest)).json() == []
    assert client.delete(f"{PRICES}/{paneer}", headers=bearer(guest)).status_code == 404


def test_only_system_foods_with_their_own_price_can_be_repriced(
    client: TestClient, guest: str, db_session: Session
) -> None:
    dish = food_id(db_session, "dish-rice-white-cooked")
    response = client.put(
        f"{PRICES}/{dish}", json={"price_inr": 1, "price_quantity_g": 100}, headers=bearer(guest)
    )
    assert response.status_code == 422
    assert "ingredients" in response.json()["error"]["message"]

    own = client.post(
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
    response = client.put(
        f"{PRICES}/{own['id']}",
        json={"price_inr": 1, "price_quantity_g": 100},
        headers=bearer(guest),
    )
    assert response.status_code == 404
    assert (
        client.put(
            f"{PRICES}/999999",
            json={"price_inr": 1, "price_quantity_g": 100},
            headers=bearer(guest),
        ).status_code
        == 404
    )


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"price_inr": -1, "price_quantity_g": 100}, "body.price_inr"),
        ({"price_inr": 10, "price_quantity_g": 0}, "body.price_quantity_g"),
        ({"price_inr": 10}, "body.price_quantity_g"),
    ],
)
def test_price_validation(
    client: TestClient, guest: str, db_session: Session, body: dict[str, Any], field: str
) -> None:
    response = client.put(
        f"{PRICES}/{food_id(db_session, 'ifct-l003')}", json=body, headers=bearer(guest)
    )
    assert response.status_code == 422
    assert field in field_errors(response)


# --- Value for money -----------------------------------------------------------------------


def test_protein_per_rupee_ranks_foods_the_user_can_eat(client: TestClient, seeded: None) -> None:
    token = with_profile(client, diet_preference="vegan", allergies=["soy"])

    page = client.get(
        "/api/v1/foods/value", params={"metric": "protein", "limit": 15}, headers=bearer(token)
    ).json()

    values = [item["per_rupee"] for item in page["items"]]
    assert values == sorted(values, reverse=True) and len(values) >= 10
    for item in page["items"]:
        food = item["food"]
        assert food["diet_class"] == "vegan" and "soy" not in food["allergens"], food["name"]
        assert food["kind"] != "recipe" and food["meal_role"] in {"protein", "dairy"}
        expected = food["per_100g"]["protein_g"] / item["cost_per_100g_inr"]
        assert item["per_rupee"] == pytest.approx(expected, rel=0.01)


def test_energy_per_rupee_leaves_out_oils_and_sugar(client: TestClient, guest: str) -> None:
    page = client.get(
        "/api/v1/foods/value", params={"metric": "kcal", "limit": 30}, headers=bearer(guest)
    ).json()
    roles = {item["food"]["meal_role"] for item in page["items"]}
    assert roles <= {"staple", "protein", "dairy", "fruit"}


def test_your_price_moves_a_food_up_the_ranking(
    client: TestClient, guest: str, db_session: Session
) -> None:
    paneer = food_id(db_session, "ifct-l003")
    client.put(
        f"{PRICES}/{paneer}",
        json={"price_inr": 10, "price_quantity_g": 1000},
        headers=bearer(guest),
    )

    top = client.get(
        "/api/v1/foods/value", params={"metric": "protein"}, headers=bearer(guest)
    ).json()["items"][0]

    assert (top["food"]["id"], top["is_your_price"]) == (paneer, True)


# --- Cheaper swaps in new plans ------------------------------------------------------------


@pytest.fixture
def paneer_meals(monkeypatch: pytest.MonkeyPatch) -> None:
    """Only paneer meals, so the budget decides whether paneer stays."""
    breakfast = t.MealTemplate(
        "paneer-breakfast",
        "Paneer bhurji with roti",
        t.B,
        (t.protein(t.PANEER, 100, 50, 200, 25), t.roti(60, 120), t.oil()),
    )
    main = t.MealTemplate(
        "paneer-main",
        "Roti, paneer and peas",
        t.MAIN,
        (t.roti(), t.protein(t.PANEER, 100, 50, 200, 25), t.item(t.PEAS, 50, 25, 100, 25), t.oil()),
    )
    monkeypatch.setattr(diet_service, "TEMPLATES", (breakfast, main))


def test_over_budget_plans_swap_expensive_foods_for_cheaper_ones(
    client: TestClient, seeded: None, paneer_meals: None
) -> None:
    rich = generate(
        client,
        with_profile(client, meals_per_day=3, daily_budget_inr=2000, diet_preference="vegetarian"),
    )
    tight = generate(
        client,
        with_profile(
            client,
            email="b@example.com",
            meals_per_day=3,
            daily_budget_inr=60,
            diet_preference="vegetarian",
        ),
    )

    assert all(
        row["food"]["name"] == "Paneer"
        for row in items(rich)
        if row["food"]["meal_role"] == "protein"
    )
    assert tight["cost"]["total_inr"] < rich["cost"]["total_inr"]
    swapped = [meal["name"] for meal in tight["meals"] if "paneer" not in meal["name"].lower()]
    assert swapped, [meal["name"] for meal in tight["meals"]]
    # Swaps respect the diet and buy more protein per rupee than paneer does.
    proteins = [row["food"] for row in items(tight) if row["food"]["meal_role"] == "protein"]
    assert proteins and all(food["diet_class"] in {"vegan", "vegetarian"} for food in proteins)

    def protein_per_rupee(plan: dict[str, Any]) -> float:
        return plan["totals"]["protein_g"] / plan["cost"]["total_inr"]

    assert protein_per_rupee(tight) > protein_per_rupee(rich)


# --- Replacing a meal ----------------------------------------------------------------------


def test_meal_options_compare_other_meals_for_the_slot(client: TestClient, guest: str) -> None:
    plan = generate(client, guest)
    lunch = plan["meals"][2]

    response = client.get(f"{DIET}/{plan['id']}/meals/lunch/options", headers=bearer(guest))

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["current"]["template_key"] == lunch["template_key"]
    assert body["current"]["cost_inr"] == pytest.approx(lunch["cost_inr"], abs=0.01)
    assert 1 <= len(body["options"]) <= 4
    for option in body["options"]:
        assert option["template_key"] != lunch["template_key"]
        assert option["totals"]["kcal"] == pytest.approx(lunch["target_kcal"], rel=0.3)
        assert option["change"]["kcal"] == pytest.approx(
            option["totals"]["kcal"] - body["current"]["totals"]["kcal"], abs=0.2
        )
        assert option["change"]["cost_inr"] == pytest.approx(
            option["cost_inr"] - body["current"]["cost_inr"], abs=0.02
        )
    # The same plan gives the same options.
    assert (
        client.get(f"{DIET}/{plan['id']}/meals/lunch/options", headers=bearer(guest)).json() == body
    )


def test_replacing_a_meal_applies_the_option_shown(client: TestClient, guest: str) -> None:
    plan = generate(client, guest)
    option = client.get(f"{DIET}/{plan['id']}/meals/dinner/options", headers=bearer(guest)).json()[
        "options"
    ][0]

    response = client.post(
        f"{DIET}/{plan['id']}/replace-meal",
        json={"meal_type": "dinner", "template_key": option["template_key"]},
        headers=bearer(guest),
    )

    assert response.status_code == 200, response.text
    dinner = response.json()["meals"][-1]
    assert (dinner["name"], dinner["template_key"]) == (option["name"], option["template_key"])
    assert [(r["food"]["id"], r["quantity_g"]) for r in dinner["items"]] == [
        (r["food"]["id"], r["quantity_g"]) for r in option["items"]
    ]
    others = [m["items"] for m in response.json()["meals"][:-1]]
    assert others == [m["items"] for m in plan["meals"][:-1]]  # only dinner changed


def test_replace_meal_validation(client: TestClient, guest: str, seeded: None) -> None:
    plan = generate(client, guest)
    lunch_key = plan["meals"][2]["template_key"]
    for key in (lunch_key, "no-such-meal", "poha"):  # current, unknown, a breakfast
        response = client.post(
            f"{DIET}/{plan['id']}/replace-meal",
            json={"meal_type": "lunch", "template_key": key},
            headers=bearer(guest),
        )
        assert response.status_code == 422, key
        assert "body.template_key" in field_errors(response)

    token = with_profile(client, meals_per_day=3)
    three = generate(client, token)
    url = f"{DIET}/{three['id']}/meals/evening_snack/options"
    assert client.get(url, headers=bearer(token)).status_code == 404  # no such meal


# --- Replacing a food ----------------------------------------------------------------------


def _dal_plan(
    client: TestClient, token: str
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """A plan with a dal in some meal, and that meal and dal."""
    for seed in range(1, 30):
        plan = generate(client, token, seed=seed)
        for meal in plan["meals"]:
            for row in meal["items"]:
                if row["food"]["name"] in {
                    "Toor dal, boiled",
                    "Moong dal, boiled",
                    "Masoor dal, boiled",
                }:
                    return plan, meal, row
    raise AssertionError("no plan with a dal in 30 seeds")


def test_food_alternatives_keep_the_protein_and_come_cheapest_first(
    client: TestClient, guest: str
) -> None:
    plan, meal, dal = _dal_plan(client, guest)

    response = client.get(
        f"{DIET}/{plan['id']}/items/{dal['id']}/alternatives", headers=bearer(guest)
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["match_by"] == "protein"
    assert body["current"]["food"]["id"] == dal["food"]["id"]
    names = [alt["food"]["name"] for alt in body["alternatives"]]
    in_meal = {row["food"]["name"] for row in meal["items"]}
    assert (
        names
        and set(names) <= {"Toor dal, boiled", "Moong dal, boiled", "Masoor dal, boiled"} - in_meal
    )
    costs = [alt["change"]["cost_inr"] for alt in body["alternatives"]]
    assert costs == sorted(costs)
    for alt in body["alternatives"]:
        assert alt["nutrients"]["protein_g"] == pytest.approx(
            dal["nutrients"]["protein_g"], rel=0.15
        )


def test_replacing_a_food_uses_the_matched_portion_and_renames_the_meal(
    client: TestClient, guest: str
) -> None:
    plan, meal, dal = _dal_plan(client, guest)
    alternative = client.get(
        f"{DIET}/{plan['id']}/items/{dal['id']}/alternatives", headers=bearer(guest)
    ).json()["alternatives"][0]

    response = client.post(
        f"{DIET}/{plan['id']}/items/{dal['id']}/replace",
        json={"food_id": alternative["food"]["id"]},
        headers=bearer(guest),
    )

    assert response.status_code == 200, response.text
    updated = next(m for m in response.json()["meals"] if m["meal_type"] == meal["meal_type"])
    row = next(r for r in updated["items"] if r["id"] == dal["id"])
    assert (row["food"]["id"], row["quantity_g"]) == (
        alternative["food"]["id"],
        alternative["quantity_g"],
    )
    old_word = dal["food"]["name"].split(",")[0].lower()
    new_word = alternative["food"]["name"].split(",")[0].lower()
    if old_word in meal["name"].lower():
        assert new_word in updated["name"].lower()
    # A food already in the meal, or an unknown food, is refused.
    other = next(r for r in updated["items"] if r["id"] != dal["id"])
    for food in (other["food"]["id"], 999999):
        response = client.post(
            f"{DIET}/{plan['id']}/items/{dal['id']}/replace",
            json={"food_id": food},
            headers=bearer(guest),
        )
        assert response.status_code == 422
        assert "body.food_id" in field_errors(response)


def test_replacing_a_food_with_chosen_grams(
    client: TestClient, guest: str, db_session: Session
) -> None:
    plan = generate(client, guest)
    row = plan["meals"][0]["items"][0]
    tofu = food_id(db_session, "usda-16426")

    response = client.post(
        f"{DIET}/{plan['id']}/items/{row['id']}/replace",
        json={"food_id": tofu, "quantity_g": 125},
        headers=bearer(guest),
    )

    changed = response.json()["meals"][0]["items"][0]
    assert (changed["food"]["id"], changed["quantity_g"]) == (tofu, 125)


# --- Data isolation ------------------------------------------------------------------------


def test_another_users_plan_cannot_be_compared_or_changed(client: TestClient, guest: str) -> None:
    plan = generate(client, guest)
    row = plan["meals"][0]["items"][0]
    other = bearer(with_profile(client, email="ravi@example.com"))

    assert (
        client.get(f"{DIET}/{plan['id']}/meals/breakfast/options", headers=other).status_code == 404
    )
    assert (
        client.post(
            f"{DIET}/{plan['id']}/replace-meal",
            json={"meal_type": "breakfast", "template_key": "poha"},
            headers=other,
        ).status_code
        == 404
    )
    assert (
        client.get(f"{DIET}/{plan['id']}/items/{row['id']}/alternatives", headers=other).status_code
        == 404
    )
    assert (
        client.post(
            f"{DIET}/{plan['id']}/items/{row['id']}/replace",
            json={"food_id": row["food"]["id"]},
            headers=other,
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"{DIET}/{plan['id']}/items/999999/alternatives", headers=bearer(guest)
        ).status_code
        == 404
    )


def test_meal_types_are_validated(client: TestClient, guest: str) -> None:
    plan = generate(client, guest)
    response = client.get(f"{DIET}/{plan['id']}/meals/brunch/options", headers=bearer(guest))
    assert response.status_code == 422
