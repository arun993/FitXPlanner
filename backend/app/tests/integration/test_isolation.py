"""Data isolation across every user-owned endpoint: a second account can neither see nor
change the first account's records. Each check expects 404 (the record "does not exist" for
the other user) or 422 (a food id in a request body that the user cannot see).

`test_every_parameterised_route_is_covered` fails when a new route with an id in its path is
added without a check here.
"""

from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.seed_exercises import seed_exercises
from app.database.seed_foods import seed_foods
from app.models import FoodItem
from app.tests.integration.helpers import VALID_PROFILE, bearer, register

API = "/api/v1"
DAY = "2025-06-02"
WEEK = "2025-06-02"

# Routes whose id is a public catalog record, the same for everyone.
PUBLIC = {("GET", "/api/v1/workouts/exercises/{exercise_id}")}


def _ok(response, status: int = 200) -> dict[str, Any]:  # noqa: ANN001
    assert response.status_code == status, response.text
    return response.json() if response.content else {}


def _account(client: TestClient, email: str) -> str:
    token = register(client, email=email)
    _ok(client.put(f"{API}/profile", json=VALID_PROFILE, headers=bearer(token)))
    return token


@pytest.fixture
def world(client: TestClient, db_session: Session) -> dict[str, Any]:
    """Records of every kind owned by account A, and a second account B."""
    seed_foods(db_session)
    seed_exercises(db_session)
    paneer = db_session.scalar(select(FoodItem.id).where(FoodItem.slug == "ifct-l003"))
    rice = db_session.scalar(select(FoodItem.id).where(FoodItem.slug == "ifct-a015"))
    a = _account(client, "owner@example.com")
    h = bearer(a)

    custom = _ok(
        client.post(
            f"{API}/foods/custom",
            json={
                "name": "Owner's ladoo",
                "category_slug": "sugars",
                "diet_class": "vegetarian",
                "serving_size_g": 40,
                "per_100g": {"protein_g": 8, "carbs_g": 55, "fat_g": 25, "kcal": 477},
            },
            headers=h,
        ),
        201,
    )
    recipe = _ok(
        client.post(
            f"{API}/foods/recipes",
            json={
                "name": "Owner's khichdi",
                "ingredients": [{"food_id": rice, "quantity_g": 100}],
                "total_yield_g": 300,
                "servings": 2,
            },
            headers=h,
        ),
        201,
    )
    _ok(
        client.put(
            f"{API}/prices/{paneer}", json={"price_inr": 300, "price_quantity_g": 1000}, headers=h
        )
    )

    plan = _ok(client.post(f"{API}/diet/generate", json={"seed": 1}, headers=h), 201)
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
    plan = _ok(
        client.put(
            f"{API}/diet/{plan['id']}",
            json={"name": plan["name"], "status": "saved", "is_active": True, "meals": meals},
            headers=h,
        )
    )
    entry = _ok(
        client.post(
            f"{API}/diary",
            json={
                "entry_date": DAY,
                "meal_type": "lunch",
                "food_id": custom["id"],
                "quantity_g": 40,
            },
            headers=h,
        ),
        201,
    )
    record = _ok(
        client.post(f"{API}/progress", json={"recorded_on": DAY, "weight_kg": 81}, headers=h), 201
    )
    workout = _ok(client.post(f"{API}/workouts/generate", json={}, headers=h), 201)
    session = _ok(
        client.post(
            f"{API}/workouts/complete",
            json={"plan_day_id": workout["days"][0]["id"], "session_date": DAY},
            headers=h,
        ),
        201,
    )
    grocery = _ok(client.post(f"{API}/grocery/generate", json={"week_start": WEEK}, headers=h), 201)

    return {
        "a": a,
        "b": _account(client, "other@example.com"),
        "paneer": paneer,
        "custom": custom["id"],
        "recipe": recipe["id"],
        "plan": plan["id"],
        "item": plan["meals"][0]["items"][0]["id"],
        "meal": plan["meals"][0]["meal_type"],
        "entry": entry["id"],
        "record": record["id"],
        "day": workout["days"][0]["id"],
        "session": session["id"],
        "list": grocery["id"],
        "grocery_item": grocery["items"][0]["id"],
    }


def _checks(w: dict[str, Any]) -> list[tuple[str, str, str, dict | None, int]]:
    """(method, route template, concrete path, body, expected status) for account B."""
    food = {
        "name": "Mine now",
        "category_slug": "sugars",
        "diet_class": "vegetarian",
        "serving_size_g": 40,
        "per_100g": {"protein_g": 8, "carbs_g": 55, "fat_g": 25, "kcal": 477},
    }
    plan_body = {
        "name": "Taken",
        "status": "saved",
        "is_active": True,
        "meals": [{"meal_type": w["meal"], "items": [{"food_id": w["paneer"], "quantity_g": 100}]}],
    }
    price = {"price_inr": 1, "price_quantity_g": 1000}
    return [
        ("GET", "/api/v1/foods/{food_id}", f"/foods/{w['custom']}", None, 404),
        ("GET", "/api/v1/foods/{food_id}", f"/foods/{w['recipe']}", None, 404),
        ("PUT", "/api/v1/foods/custom/{food_id}", f"/foods/custom/{w['custom']}", food, 404),
        ("DELETE", "/api/v1/foods/custom/{food_id}", f"/foods/custom/{w['custom']}", None, 404),
        (
            "PUT",
            "/api/v1/foods/recipes/{food_id}",
            f"/foods/recipes/{w['recipe']}",
            {
                "name": "Mine",
                "ingredients": [{"food_id": w["paneer"], "quantity_g": 100}],
                "total_yield_g": 100,
                "servings": 1,
            },
            404,
        ),
        ("DELETE", "/api/v1/foods/recipes/{food_id}", f"/foods/recipes/{w['recipe']}", None, 404),
        ("GET", "/api/v1/diet/{plan_id}", f"/diet/{w['plan']}", None, 404),
        ("PUT", "/api/v1/diet/{plan_id}", f"/diet/{w['plan']}", plan_body, 404),
        ("DELETE", "/api/v1/diet/{plan_id}", f"/diet/{w['plan']}", None, 404),
        (
            "GET",
            "/api/v1/diet/{plan_id}/meals/{meal_type}/options",
            f"/diet/{w['plan']}/meals/{w['meal']}/options",
            None,
            404,
        ),
        (
            "POST",
            "/api/v1/diet/{plan_id}/replace-meal",
            f"/diet/{w['plan']}/replace-meal",
            {"meal_type": w["meal"], "template_key": "poha"},
            404,
        ),
        (
            "GET",
            "/api/v1/diet/{plan_id}/items/{item_id}/alternatives",
            f"/diet/{w['plan']}/items/{w['item']}/alternatives",
            None,
            404,
        ),
        (
            "POST",
            "/api/v1/diet/{plan_id}/items/{item_id}/replace",
            f"/diet/{w['plan']}/items/{w['item']}/replace",
            {"food_id": w["paneer"]},
            404,
        ),
        # B has set no price of its own; A's price stays A's.
        ("PUT", "/api/v1/prices/{food_id}", f"/prices/{w['custom']}", price, 404),
        ("DELETE", "/api/v1/prices/{food_id}", f"/prices/{w['paneer']}", None, 404),
        (
            "PUT",
            "/api/v1/diary/{entry_id}",
            f"/diary/{w['entry']}",
            {"meal_type": "lunch", "quantity_g": 10},
            404,
        ),
        ("DELETE", "/api/v1/diary/{entry_id}", f"/diary/{w['entry']}", None, 404),
        (
            "PUT",
            "/api/v1/progress/{record_id}",
            f"/progress/{w['record']}",
            {"recorded_on": DAY, "weight_kg": 70},
            404,
        ),
        ("DELETE", "/api/v1/progress/{record_id}", f"/progress/{w['record']}", None, 404),
        (
            "DELETE",
            "/api/v1/workouts/sessions/{session_id}",
            f"/workouts/sessions/{w['session']}",
            None,
            404,
        ),
        (
            "PUT",
            "/api/v1/grocery/items/{item_id}",
            f"/grocery/items/{w['grocery_item']}",
            {"quantity": 1, "unit": "kg", "is_purchased": True},
            404,
        ),
        (
            "DELETE",
            "/api/v1/grocery/items/{item_id}",
            f"/grocery/items/{w['grocery_item']}",
            None,
            404,
        ),
        # Ids of A's records inside request bodies.
        (
            "POST",
            "",
            "/diary",
            {"entry_date": DAY, "meal_type": "lunch", "food_id": w["custom"], "quantity_g": 40},
            422,
        ),
        (
            "POST",
            "",
            "/calculator/food",
            {"items": [{"food_id": w["custom"], "quantity_g": 40}]},
            422,
        ),
        (
            "POST",
            "",
            "/foods/recipes",
            {
                "name": "Borrowed",
                "ingredients": [{"food_id": w["custom"], "quantity_g": 40}],
                "total_yield_g": 40,
                "servings": 1,
            },
            422,
        ),
        (
            "POST",
            "",
            "/workouts/complete",
            {"plan_day_id": w["day"], "session_date": DAY},
            404,
        ),
        (
            "POST",
            "",
            "/grocery/items",
            {"list_id": w["list"], "name": "Tea", "quantity": 1, "unit": "pack"},
            404,
        ),
        (
            "POST",
            "",
            "/grocery/generate",
            {"week_start": WEEK, "diet_plan_id": w["plan"]},
            404,
        ),
        ("POST", "", "/diary/copy-plan", {"entry_date": DAY}, 404),  # B has no saved plan
    ]


def test_another_account_cannot_reach_any_record(client: TestClient, world: dict[str, Any]) -> None:
    other = bearer(world["b"])
    failures = []
    for method, _, path, body, expected in _checks(world):
        response = client.request(method, f"{API}{path}", json=body, headers=other)
        if response.status_code != expected:
            failures.append(f"{method} {path}: {response.status_code} {response.text[:120]}")
    assert failures == []


def test_lists_show_nothing_of_the_other_account(client: TestClient, world: dict[str, Any]) -> None:
    other = bearer(world["b"])
    empty = {
        "/diet/history": lambda body: body["total"] == 0,
        f"/diary?date={DAY}": lambda body: body["entry_count"] == 0,
        f"/diary/summary?start={DAY}&end={DAY}": lambda body: body["logged_days"] == 0,
        "/progress/history": lambda body: body["total"] == 0,
        f"/workouts/sessions?start={DAY}&end={DAY}": lambda body: body["total"] == 0,
        "/prices": lambda body: body == [],
        "/foods?mine=true": lambda body: body["total"] == 0,
        "/assistant/history": lambda body: body["items"] == [],
    }
    for path, check in empty.items():
        response = client.get(f"{API}{path}", headers=other)
        assert response.status_code == 200, (path, response.text)
        assert check(response.json()), (path, response.json())
    for path in ("/diet/current", "/workouts", "/grocery"):
        assert client.get(f"{API}{path}", headers=other).status_code == 404, path
    names = [f["name"] for f in client.get(f"{API}/foods?q=owner", headers=other).json()["items"]]
    assert names == []


def test_the_owner_still_has_everything(client: TestClient, world: dict[str, Any]) -> None:
    # The other account's attempts changed nothing.
    test_another_account_cannot_reach_any_record(client, world)
    mine = bearer(world["a"])
    assert client.get(f"{API}/diet/{world['plan']}", headers=mine).status_code == 200
    assert client.get(f"{API}/diary?date={DAY}", headers=mine).json()["entry_count"] == 1
    assert client.get(f"{API}/progress/history", headers=mine).json()["total"] == 1
    assert client.get(f"{API}/prices", headers=mine).json()[0]["price_inr"] == 300
    grocery = client.get(f"{API}/grocery", headers=mine).json()
    assert grocery["id"] == world["list"] and not grocery["items"][0]["is_purchased"]


def test_every_parameterised_route_is_covered(app: FastAPI) -> None:
    routes = {
        (method.upper(), path)
        for path, operations in app.openapi()["paths"].items()
        if "{" in path
        for method in operations
    }
    covered = {(method, template) for method, template, *_ in _checks(dict.fromkeys(_KEYS, 1))}
    assert routes - covered - PUBLIC == set()


_KEYS = [
    "a",
    "b",
    "paneer",
    "custom",
    "recipe",
    "plan",
    "item",
    "meal",
    "entry",
    "record",
    "day",
    "session",
    "list",
    "grocery_item",
]
