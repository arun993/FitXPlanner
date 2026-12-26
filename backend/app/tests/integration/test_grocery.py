"""Grocery lists: 7 days of the saved plan with dishes as raw foods, buying units, costs from
your prices, items you add, marking items bought, making a list again, and data isolation."""

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.seed_foods import seed_foods
from app.models import FoodItem
from app.services import grocery_service
from app.tests.integration.helpers import VALID_PROFILE, bearer, field_errors, register, start_guest

GROCERY = "/api/v1/grocery"
WEEK = "2025-06-02"  # a Monday


@pytest.fixture
def seeded(db_session: Session) -> None:
    seed_foods(db_session)


@pytest.fixture
def guest(client: TestClient, seeded: None) -> str:
    return start_guest(client)  # ₹150 a day


def food(db: Session, slug: str) -> FoodItem:
    found = db.scalar(select(FoodItem).where(FoodItem.slug == slug))
    assert found is not None
    return found


def save_plan(
    client: TestClient, token: str, foods: dict[int, float] | None = None
) -> dict[str, Any]:
    """Generate a plan, optionally put these foods (id: grams a day) into its first meal and
    empty the others, and save it as the plan the user follows."""
    plan = client.post("/api/v1/diet/generate", json={"seed": 1}, headers=bearer(token)).json()
    meals = [
        {
            "meal_type": meal["meal_type"],
            "items": [
                {"food_id": row["food"]["id"], "quantity_g": row["quantity_g"]}
                for row in meal["items"]
            ],
        }
        for meal in plan["meals"]
    ]
    if foods is not None:
        meals[0]["items"] = [{"food_id": f, "quantity_g": g} for f, g in foods.items()]
        for meal in meals[1:]:
            meal["items"] = [meals[0]["items"][0]]
    body = {"name": plan["name"], "status": "saved", "is_active": True, "meals": meals}
    response = client.put(f"/api/v1/diet/{plan['id']}", json=body, headers=bearer(token))
    assert response.status_code == 200, response.text
    return response.json()


def generate(client: TestClient, token: str, week: str = WEEK, **body: Any) -> dict[str, Any]:
    response = client.post(
        f"{GROCERY}/generate", json={"week_start": week, **body}, headers=bearer(token)
    )
    assert response.status_code == 201, response.text
    return response.json()


def by_name(grocery: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {item["name"]: item for item in grocery["items"]}


@pytest.fixture
def week_foods(db_session: Session) -> dict[str, FoodItem]:
    return {
        slug: food(db_session, slug)
        for slug in (
            "dish-rice-white-cooked",  # 100 g raw rice cooks to 285.4 g
            "ifct-a015",  # the raw rice
            "ifct-l002",  # cow's milk, priced by the litre (1,030 g)
            "ifct-m001",  # eggs, priced by the egg (50 g)
            "usda-18075",  # whole wheat bread, by the 400 g loaf
            "ifct-a019",  # atta, by the kg
            "ifct-t012",  # sunflower oil, by the litre (910 g)
        )
    }


def test_lists_need_sign_in_and_a_saved_plan(client: TestClient, guest: str) -> None:
    assert client.get(GROCERY).status_code == 401
    response = client.post(f"{GROCERY}/generate", json={"week_start": WEEK}, headers=bearer(guest))
    assert response.status_code == 404
    assert response.json()["error"]["message"] == grocery_service.NO_SAVED_PLAN
    assert client.get(GROCERY, headers=bearer(guest)).status_code == 404


def test_a_week_of_the_plan_as_raw_foods_in_amounts_you_can_buy(
    client: TestClient, guest: str, week_foods: dict[str, FoodItem]
) -> None:
    f = week_foods
    # Breakfast holds these; the other four meals hold 300 g of cooked rice each.
    plan = save_plan(
        client,
        guest,
        {
            f["dish-rice-white-cooked"].id: 300,
            f["ifct-l002"].id: 250,
            f["ifct-m001"].id: 100,
            f["usda-18075"].id: 64,
            f["ifct-a019"].id: 90,
            f["ifct-t012"].id: 5,
        },
    )
    grocery = generate(client, guest)

    assert (grocery["week_start"], grocery["week_end"], grocery["days"]) == (
        WEEK,
        "2025-06-08",
        7,
    )
    assert (grocery["name"], grocery["diet_plan_id"], grocery["diet_plan_name"]) == (
        "Week of 2 June 2025",
        plan["id"],
        plan["name"],
    )
    assert grocery["weekly_budget_inr"] == 1050  # ₹150 × 7
    items = by_name(grocery)
    # Cooked rice becomes raw rice: 5 meals × 300 g × 7 days × 100 / 285.4 = 3,679 g.
    rice = items[f["ifct-a015"].name]
    assert (rice["quantity"], rice["unit"], rice["units"]) == (3.7, "kg", ["g", "kg"])
    assert f["dish-rice-white-cooked"].name not in items
    assert (items[f["ifct-l002"].name]["quantity"], items[f["ifct-l002"].name]["unit"]) == (
        2.0,  # 1,750 g is 1.7 litres: 2 litres
        "l",
    )
    assert items[f["ifct-l002"].name]["units"] == ["ml", "l"]
    assert (items[f["ifct-m001"].name]["quantity"], items[f["ifct-m001"].name]["unit"]) == (
        14,
        "piece",
    )
    assert (items[f["usda-18075"].name]["quantity"], items[f["usda-18075"].name]["unit"]) == (
        2,  # 448 g of bread: 2 loaves of 400 g
        "pack",
    )
    assert (items[f["ifct-a019"].name]["quantity"], items[f["ifct-a019"].name]["unit"]) == (
        650,
        "g",
    )
    assert (items[f["ifct-t012"].name]["quantity"], items[f["ifct-t012"].name]["unit"]) == (
        500,
        "ml",
    )
    # Costs: the price per 100 g × the grams bought.
    assert items[f["ifct-m001"].name]["estimated_cost_inr"] == 14 * 7
    assert items[f["ifct-l002"].name]["estimated_cost_inr"] == pytest.approx(128, abs=0.01)
    assert items[f["ifct-a019"].name]["estimated_cost_inr"] == pytest.approx(31.2, abs=0.01)
    total = sum(item["estimated_cost_inr"] for item in grocery["items"])
    totals = grocery["totals"]
    assert totals["estimated_total_inr"] == pytest.approx(total, abs=0.01)
    assert totals["remaining_budget_inr"] == pytest.approx(1050 - total, abs=0.01)
    assert (totals["purchased_inr"], totals["unpriced_items"], totals["is_estimate"]) == (
        0,
        0,
        True,
    )
    assert "estimate" in grocery["cost_basis"]
    # Grouped by category: cereals before dairy and eggs, oils last of these.
    categories = [item["category"]["slug"] for item in grocery["items"]]
    assert categories == sorted(categories, key=categories.index)
    assert client.get(GROCERY, headers=bearer(guest)).json() == grocery


def test_your_prices_change_the_list_when_it_is_read(
    client: TestClient, guest: str, week_foods: dict[str, FoodItem]
) -> None:
    eggs = week_foods["ifct-m001"]
    save_plan(client, guest, {week_foods["ifct-a019"].id: 30, eggs.id: 100})
    before = by_name(generate(client, guest))[eggs.name]
    client.put(
        f"/api/v1/prices/{eggs.id}",
        json={"price_inr": 60, "price_quantity_g": 600},
        headers=bearer(guest),
    )
    after = by_name(client.get(GROCERY, headers=bearer(guest)).json())[eggs.name]
    assert before["quantity"] == after["quantity"] == 14
    assert (before["estimated_cost_inr"], after["estimated_cost_inr"]) == (98, 70)


def test_marking_bought_and_changing_quantities(
    client: TestClient, guest: str, week_foods: dict[str, FoodItem]
) -> None:
    atta = week_foods["ifct-a019"]
    save_plan(client, guest, {atta.id: 90})
    grocery = generate(client, guest)
    item = by_name(grocery)[atta.name]  # 3,150 g: 3.2 kg

    def put(**body: Any):  # noqa: ANN202
        full = {"quantity": item["quantity"], "unit": item["unit"], "is_purchased": False}
        return client.put(
            f"{GROCERY}/items/{item['id']}", json={**full, **body}, headers=bearer(guest)
        )

    response = put(quantity=5, unit="kg", is_purchased=True)
    assert response.status_code == 200, response.text
    changed = by_name(response.json())[atta.name]
    assert (changed["quantity"], changed["unit"], changed["is_purchased"]) == (5, "kg", True)
    assert changed["estimated_cost_inr"] == 240  # ₹48 a kg
    totals = response.json()["totals"]
    assert totals["purchased_inr"] == 240
    assert totals["to_buy_inr"] == pytest.approx(totals["estimated_total_inr"] - 240)

    assert by_name(put(quantity=500, unit="g").json())[atta.name]["estimated_cost_inr"] == 24
    response = put(unit="piece")
    assert response.status_code == 422
    assert response.json()["error"]["message"] == "Give Wheat flour, atta in g or kg."
    response = put(name="Chakki atta")
    assert response.status_code == 422
    assert "body.name" in field_errors(response)
    assert put(quantity=0).status_code == 422


def test_items_you_add(client: TestClient, guest: str, week_foods: dict[str, FoodItem]) -> None:
    save_plan(client, guest, {week_foods["ifct-a019"].id: 90})
    grocery = generate(client, guest)
    planned_total = grocery["totals"]["estimated_total_inr"]

    response = client.post(
        f"{GROCERY}/items",
        json={
            "list_id": grocery["id"],
            "name": "  Dish soap ",
            "quantity": 1,
            "unit": "piece",
            "estimated_cost_inr": 45,
        },
        headers=bearer(guest),
    )
    assert response.status_code == 201, response.text
    soap = by_name(response.json())["Dish soap"]
    assert (soap["is_custom"], soap["food_id"], soap["category"]) == (True, None, None)
    assert soap["units"] == ["g", "kg", "ml", "l", "piece", "pack"]
    assert response.json()["totals"]["estimated_total_inr"] == planned_total + 45

    unpriced = client.post(
        f"{GROCERY}/items",
        json={
            "list_id": grocery["id"],
            "name": "Coriander",
            "quantity": 2,
            "unit": "pack",
            "category_slug": "vegetables",
        },
        headers=bearer(guest),
    ).json()
    coriander = by_name(unpriced)["Coriander"]
    assert coriander["category"] == {"slug": "vegetables", "name": coriander["category"]["name"]}
    assert unpriced["totals"]["unpriced_items"] == 1

    response = client.put(
        f"{GROCERY}/items/{soap['id']}",
        json={
            "quantity": 2,
            "unit": "piece",
            "is_purchased": True,
            "name": "Dishwash liquid",
            "estimated_cost_inr": 90,
        },
        headers=bearer(guest),
    )
    assert response.status_code == 200, response.text
    renamed = by_name(response.json())["Dishwash liquid"]
    assert (renamed["quantity"], renamed["estimated_cost_inr"], renamed["is_purchased"]) == (
        2,
        90,
        True,
    )
    assert (
        client.delete(f"{GROCERY}/items/{coriander['id']}", headers=bearer(guest)).status_code
        == 204
    )
    after = client.get(GROCERY, headers=bearer(guest)).json()
    assert "Coriander" not in by_name(after)

    response = client.post(
        f"{GROCERY}/items",
        json={"list_id": grocery["id"], "name": "x", "quantity": 1, "unit": "piece",
              "category_slug": "nonsense"},
        headers=bearer(guest),
    )  # fmt: skip
    assert response.status_code == 422
    assert field_errors(response) == {"body.category_slug": "Choose one of the categories"}


def test_making_the_list_again_keeps_what_you_added_and_bought(
    client: TestClient, guest: str, week_foods: dict[str, FoodItem]
) -> None:
    atta, eggs = week_foods["ifct-a019"], week_foods["ifct-m001"]
    save_plan(client, guest, {atta.id: 90, eggs.id: 100})
    grocery = generate(client, guest)
    egg_item = by_name(grocery)[eggs.name]
    client.put(
        f"{GROCERY}/items/{egg_item['id']}",
        json={"quantity": 14, "unit": "piece", "is_purchased": True},
        headers=bearer(guest),
    )
    client.post(
        f"{GROCERY}/items",
        json={"list_id": grocery["id"], "name": "Tea", "quantity": 250, "unit": "g"},
        headers=bearer(guest),
    )

    again = generate(client, guest)
    items = by_name(again)
    assert items[eggs.name]["is_purchased"] is True
    assert items[atta.name]["is_purchased"] is False
    assert items["Tea"]["is_custom"] is True
    assert [item["name"] for item in again["items"]][-1] == "Tea"

    # Another week is a list of its own; the latest week is the one shown.
    next_week = generate(client, guest, week="2025-06-09")
    assert "Tea" not in by_name(next_week)
    assert client.get(GROCERY, headers=bearer(guest)).json()["week_start"] == "2025-06-09"
    first = client.get(GROCERY, params={"week_start": WEEK}, headers=bearer(guest)).json()
    assert first["id"] == again["id"]
    assert (
        client.get(GROCERY, params={"week_start": "2025-06-16"}, headers=bearer(guest)).status_code
        == 404
    )


def test_old_weeks_are_dropped(
    client: TestClient, guest: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(grocery_service, "MAX_LISTS", 2)
    save_plan(client, guest)
    for week in ("2025-06-02", "2025-06-09", "2025-06-16"):
        generate(client, guest, week=week)
    assert (
        client.get(GROCERY, params={"week_start": "2025-06-02"}, headers=bearer(guest)).status_code
        == 404
    )
    assert (
        client.get(GROCERY, params={"week_start": "2025-06-09"}, headers=bearer(guest)).status_code
        == 200
    )


def test_a_named_plan_and_a_deleted_plan(client: TestClient, guest: str) -> None:
    saved = save_plan(client, guest)
    draft = client.post("/api/v1/diet/generate", json={"seed": 2}, headers=bearer(guest)).json()
    from_draft = generate(client, guest, diet_plan_id=draft["id"])
    assert from_draft["diet_plan_id"] == draft["id"]

    grocery = generate(client, guest, diet_plan_id=saved["id"])
    client.delete(f"/api/v1/diet/{saved['id']}", headers=bearer(guest))
    kept = client.get(GROCERY, params={"week_start": WEEK}, headers=bearer(guest)).json()
    assert (kept["id"], kept["diet_plan_id"], kept["diet_plan_name"]) == (grocery["id"], None, None)
    assert kept["items"] == grocery["items"]


def test_week_validation(client: TestClient, guest: str) -> None:
    save_plan(client, guest)
    far = (datetime.now(UTC).date() + timedelta(days=40)).isoformat()
    for body, field in (
        ({"week_start": far}, "body.week_start"),
        ({"week_start": "1999-12-27"}, "body.week_start"),
        ({}, "body.week_start"),
        ({"week_start": WEEK, "days": 14}, "body.days"),
    ):
        response = client.post(f"{GROCERY}/generate", json=body, headers=bearer(guest))
        assert response.status_code == 422
        assert field in field_errors(response)


def test_another_users_lists_stay_private(client: TestClient, guest: str) -> None:
    saved = save_plan(client, guest)
    grocery = generate(client, guest)
    item = grocery["items"][0]
    other = register(client, email="other@example.com")
    client.put("/api/v1/profile", json=VALID_PROFILE, headers=bearer(other))

    assert client.get(GROCERY, headers=bearer(other)).status_code == 404
    response = client.post(
        f"{GROCERY}/generate",
        json={"week_start": WEEK, "diet_plan_id": saved["id"]},
        headers=bearer(other),
    )
    assert response.status_code == 404
    update = {"quantity": 1, "unit": item["unit"], "is_purchased": True}
    assert (
        client.put(f"{GROCERY}/items/{item['id']}", json=update, headers=bearer(other)).status_code
        == 404
    )
    assert client.delete(f"{GROCERY}/items/{item['id']}", headers=bearer(other)).status_code == 404
    custom = {"list_id": grocery["id"], "name": "Tea", "quantity": 1, "unit": "pack"}
    assert client.post(f"{GROCERY}/items", json=custom, headers=bearer(other)).status_code == 404
    assert client.get(GROCERY, headers=bearer(guest)).json() == grocery
