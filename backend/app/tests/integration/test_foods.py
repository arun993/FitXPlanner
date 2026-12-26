"""Food search and details, custom foods, recipes and the calorie calculator."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.data.foods.build import PRICE_BASIS
from app.database.seed_foods import seed_foods
from app.models import FoodItem
from app.services import food_service
from app.tests.integration.helpers import VALID_PROFILE, bearer, field_errors, register

FOODS = "/api/v1/foods"
CALCULATOR = "/api/v1/calculator/food"

# 30 g protein, 40 g carbs, 15 g fat, 5 g fibre: 4×30 + 4×40 + 9×15 + 2×5 = 425 kcal.
PROTEIN_BAR: dict[str, Any] = {
    "name": "Protein bar, peanut",
    "category_slug": "packaged",
    "diet_class": "vegetarian",
    "serving_unit": "bar",
    "serving_size_g": 60,
    "per_100g": {
        "protein_g": 30,
        "carbs_g": 40,
        "fat_g": 15,
        "fibre_g": 5,
        "sugar_g": 12,
        "sodium_mg": 250,
        "kcal": 425,
    },
    "allergens": ["peanut", "milk"],
    "price_inr": 100,
    "price_quantity_g": 60,
    "price_unit_label": "1 bar",
    "source_ref": "Pack label",
}


@pytest.fixture
def seeded(db_session: Session) -> None:
    seed_foods(db_session)


@pytest.fixture
def token(client: TestClient, seeded: None) -> str:
    return register(client)


def food_id(db: Session, slug: str) -> int:
    found = db.scalar(select(FoodItem.id).where(FoodItem.slug == slug))
    assert found is not None, slug
    return found


def search(client: TestClient, token: str, **params: Any) -> dict[str, Any]:
    response = client.get(FOODS, params=params, headers=bearer(token))
    assert response.status_code == 200, response.text
    return response.json()


def names(page: dict[str, Any]) -> list[str]:
    return [item["name"] for item in page["items"]]


def create(client: TestClient, token: str, path: str, body: dict[str, Any]) -> dict[str, Any]:
    response = client.post(f"{FOODS}/{path}", json=body, headers=bearer(token))
    assert response.status_code == 201, response.text
    return response.json()


def recipe_body(*ingredients: tuple[int, float], **overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "name": "Ghee rice",
        "ingredients": [{"food_id": i, "quantity_g": grams} for i, grams in ingredients],
        "total_yield_g": 300,
        "servings": 2,
    }
    body.update(overrides)
    return body


# --- Access ------------------------------------------------------------------------------


def test_food_routes_need_sign_in(client: TestClient, seeded: None) -> None:
    assert client.get(FOODS).status_code == 401
    assert client.get(f"{FOODS}/categories").status_code == 401
    assert client.post(CALCULATOR, json={"items": []}).status_code == 401


# --- Search ------------------------------------------------------------------------------


def test_search_finds_regional_names(client: TestClient, token: str) -> None:
    assert names(search(client, token, q="dahi")) == ["Curd (plain yogurt, whole milk)"]
    arhar = names(search(client, token, q="arhar"))
    assert "Red gram, dal" in arhar and "Toor dal, boiled" in arhar


def test_search_ranks_exact_then_starting_matches_first(client: TestClient, token: str) -> None:
    assert names(search(client, token, q="ghee"))[0] == "Ghee"
    rice = names(search(client, token, q="rice"))
    assert all(name.lower().startswith("rice") for name in rice[:5])


def test_search_needs_every_word(client: TestClient, token: str) -> None:
    found = names(search(client, token, q="rice  COOKED"))
    assert found == ["Rice, brown, cooked", "Rice, white, cooked"]


@pytest.mark.parametrize("query", ["_", "\\", "ri%e", "r_ce"])
def test_search_treats_wildcards_as_text(client: TestClient, token: str, query: str) -> None:
    assert search(client, token, q=query)["total"] == 0


def test_search_matches_percent_signs_literally(client: TestClient, token: str) -> None:
    assert names(search(client, token, q="2%")) == ["Milk, reduced fat (2% fat)"]


def test_search_filters_and_pages(client: TestClient, token: str) -> None:
    dairy = search(client, token, category="dairy", limit=50)
    assert dairy["total"] > 0
    assert {item["category"]["slug"] for item in dairy["items"]} == {"dairy"}

    vegan = names(search(client, token, diet="vegan", limit=50, q="milk"))
    assert "Soy milk, unfortified" in vegan
    assert not any(name.startswith("Milk") for name in vegan)
    vegetarian = search(client, token, diet="vegetarian", q="egg")
    assert all(item["diet_class"] in {"vegan", "vegetarian"} for item in vegetarian["items"])

    dishes = search(client, token, kind="recipe", limit=50)
    assert dishes["total"] == 9

    first = search(client, token, limit=5)
    second = search(client, token, limit=5, offset=5)
    assert first["total"] == second["total"] == 525
    assert len(second["items"]) == 5
    assert not set(names(first)) & set(names(second))
    assert all(item["is_common"] for item in first["items"])  # everyday foods first


def test_search_rejects_bad_paging(client: TestClient, token: str) -> None:
    response = client.get(FOODS, params={"limit": 500}, headers=bearer(token))
    assert response.status_code == 422
    assert "query.limit" in field_errors(response)


def test_categories_come_in_display_order(client: TestClient, token: str) -> None:
    response = client.get(f"{FOODS}/categories", headers=bearer(token))
    assert response.status_code == 200
    slugs = [category["slug"] for category in response.json()]
    assert slugs[:3] == ["cereals-millets", "pulses-legumes", "cooked-dishes"]


# --- Details -----------------------------------------------------------------------------


def test_food_detail_shows_source_and_estimated_cost(
    client: TestClient, token: str, db_session: Session
) -> None:
    response = client.get(f"{FOODS}/{food_id(db_session, 'ifct-a015')}", headers=bearer(token))
    assert response.status_code == 200
    rice = response.json()
    assert (rice["source"], rice["source_ref"]) == ("IFCT 2017 (ICMR-NIN)", "A015")
    assert rice["per_100g"]["protein_g"] == 7.94
    assert "chawal" in rice["aliases"]
    assert rice["cost"]["is_estimate"] is True
    assert rice["cost"]["basis"] == PRICE_BASIS
    # ₹55 buys 1000 g: 100 g costs ₹5.50.
    assert rice["cost"]["per_100g_inr"] == 5.5
    assert rice["recipe"] is None


def test_dish_detail_lists_ingredients_and_costs_them(
    client: TestClient, token: str, db_session: Session
) -> None:
    dish_id = food_id(db_session, "dish-rice-white-cooked")
    dish = client.get(f"{FOODS}/{dish_id}", headers=bearer(token)).json()
    assert dish["kind"] == "recipe"
    recipe = dish["recipe"]
    assert recipe["ingredients"][0]["name"] == "Rice, raw, milled"
    expected = 5.5 * recipe["ingredients"][0]["quantity_g"] / recipe["total_yield_g"]
    assert dish["cost"]["per_100g_inr"] == pytest.approx(expected, abs=0.01)
    assert dish["cost"]["price_inr"] is None


def test_unknown_food_is_not_found(client: TestClient, token: str) -> None:
    response = client.get(f"{FOODS}/999999", headers=bearer(token))
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


# --- Custom foods ------------------------------------------------------------------------


def test_custom_food_lifecycle(client: TestClient, token: str) -> None:
    created = create(client, token, "custom", PROTEIN_BAR)
    assert created["is_own"] is True
    assert created["kind"] == "custom"
    assert (created["source"], created["source_ref"]) == ("Your entry", "Pack label")
    assert created["allergens"] == ["milk", "peanut"]
    assert created["cost"]["basis"] == "Your estimate"
    assert created["cost"]["per_serving_inr"] == 100

    found = search(client, token, q="protein")
    assert found["items"][0]["id"] == created["id"]  # your own foods come first
    assert names(search(client, token, mine=True)) == ["Protein bar, peanut"]

    changed = {**PROTEIN_BAR, "name": "Protein bar, almond", "allergens": ["tree_nut"]}
    response = client.put(f"{FOODS}/custom/{created['id']}", json=changed, headers=bearer(token))
    assert response.status_code == 200, response.text
    assert response.json()["allergens"] == ["tree_nut"]

    response = client.delete(f"{FOODS}/custom/{created['id']}", headers=bearer(token))
    assert response.status_code == 204
    assert client.get(f"{FOODS}/{created['id']}", headers=bearer(token)).status_code == 404
    assert search(client, token, mine=True)["total"] == 0
    create(client, token, "custom", changed)  # the name is free again


@pytest.mark.parametrize(
    ("change", "field"),
    [
        ({"per_100g": {**PROTEIN_BAR["per_100g"], "kcal": 200}}, "per_100g.kcal"),
        ({"per_100g": {**PROTEIN_BAR["per_100g"], "fat_g": 40}}, "per_100g.fat_g"),
        ({"per_100g": {**PROTEIN_BAR["per_100g"], "sugar_g": 41}}, "per_100g.sugar_g"),
        ({"price_quantity_g": None}, "price_quantity_g"),
        ({"price_inr": None}, "price_quantity_g"),
        ({"serving_size_g": 0}, "serving_size_g"),
        ({"name": " x "}, "name"),
        ({"allergens": ["nuts"]}, "allergens.0"),
    ],
)
def test_custom_food_validation(
    client: TestClient, token: str, change: dict[str, Any], field: str
) -> None:
    response = client.post(f"{FOODS}/custom", json={**PROTEIN_BAR, **change}, headers=bearer(token))
    assert response.status_code == 422
    assert f"body.{field}" in field_errors(response), field_errors(response)


def test_calorie_mismatch_explains_the_expected_value(client: TestClient, token: str) -> None:
    body = {**PROTEIN_BAR, "per_100g": {**PROTEIN_BAR["per_100g"], "kcal": 200}}
    response = client.post(f"{FOODS}/custom", json=body, headers=bearer(token))
    assert "= 425 kcal" in field_errors(response)["body.per_100g.kcal"]


def test_custom_food_needs_a_known_category(client: TestClient, token: str) -> None:
    body = {**PROTEIN_BAR, "category_slug": "snacks"}
    response = client.post(f"{FOODS}/custom", json=body, headers=bearer(token))
    assert response.status_code == 422
    assert "body.category_slug" in field_errors(response)


def test_own_food_names_must_be_unique(client: TestClient, token: str) -> None:
    create(client, token, "custom", PROTEIN_BAR)
    body = {**PROTEIN_BAR, "name": "PROTEIN BAR, PEANUT"}
    response = client.post(f"{FOODS}/custom", json=body, headers=bearer(token))
    assert response.status_code == 409
    assert "body.name" in field_errors(response)
    # A system food's name may be reused for your own version.
    create(client, token, "custom", {**PROTEIN_BAR, "name": "Ghee"})


def test_own_foods_are_limited(
    client: TestClient, token: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(food_service, "MAX_OWN_FOODS", 1)
    create(client, token, "custom", PROTEIN_BAR)
    response = client.post(
        f"{FOODS}/custom", json={**PROTEIN_BAR, "name": "Second bar"}, headers=bearer(token)
    )
    assert response.status_code == 409
    assert "up to 1 foods" in response.json()["error"]["message"]


def test_system_foods_cannot_be_edited(client: TestClient, token: str, db_session: Session) -> None:
    rice = food_id(db_session, "ifct-a015")
    assert (
        client.put(f"{FOODS}/custom/{rice}", json=PROTEIN_BAR, headers=bearer(token)).status_code
        == 404
    )
    assert client.delete(f"{FOODS}/custom/{rice}", headers=bearer(token)).status_code == 404
    dish = food_id(db_session, "dish-rice-white-cooked")
    assert client.delete(f"{FOODS}/recipes/{dish}", headers=bearer(token)).status_code == 404


# --- Data isolation ----------------------------------------------------------------------


def test_another_users_foods_do_not_exist_for_you(
    client: TestClient, token: str, db_session: Session
) -> None:
    bar = create(client, token, "custom", PROTEIN_BAR)
    rice = food_id(db_session, "ifct-a015")
    dish = create(client, token, "recipes", recipe_body((rice, 100), (bar["id"], 20)))
    other = register(client, email="ravi@example.com", full_name="Ravi")
    headers = bearer(other)

    assert "Protein bar, peanut" not in names(search(client, other, q="protein bar"))
    assert search(client, other, mine=True)["total"] == 0
    for food in (bar, dish):
        assert client.get(f"{FOODS}/{food['id']}", headers=headers).status_code == 404
    assert (
        client.put(f"{FOODS}/custom/{bar['id']}", json=PROTEIN_BAR, headers=headers).status_code
        == 404
    )
    assert client.delete(f"{FOODS}/custom/{bar['id']}", headers=headers).status_code == 404
    body = recipe_body((rice, 100))
    assert (
        client.put(f"{FOODS}/recipes/{dish['id']}", json=body, headers=headers).status_code == 404
    )
    assert client.delete(f"{FOODS}/recipes/{dish['id']}", headers=headers).status_code == 404

    response = client.post(
        CALCULATOR, json={"items": [{"food_id": bar["id"], "quantity_g": 60}]}, headers=headers
    )
    assert response.status_code == 422
    assert "body.items.0.food_id" in field_errors(response)

    response = client.post(f"{FOODS}/recipes", json=recipe_body((bar["id"], 20)), headers=headers)
    assert response.status_code == 422
    assert "body.ingredients.0.food_id" in field_errors(response)

    profile = {**VALID_PROFILE, "preferred_food_ids": [bar["id"]]}
    assert client.put("/api/v1/profile", json=profile, headers=headers).status_code == 422

    # The owner still has both.
    assert client.get(f"{FOODS}/{dish['id']}", headers=bearer(token)).status_code == 200


# --- Recipes -----------------------------------------------------------------------------


def test_recipe_nutrition_diet_allergens_and_cost_come_from_ingredients(
    client: TestClient, token: str, db_session: Session
) -> None:
    rice = client.get(f"{FOODS}/{food_id(db_session, 'ifct-a015')}", headers=bearer(token)).json()
    ghee = client.get(f"{FOODS}/{food_id(db_session, 'ifct-t013')}", headers=bearer(token)).json()

    dish = create(client, token, "recipes", recipe_body((rice["id"], 100), (ghee["id"], 10)))

    # 100 g rice + 10 g ghee, spread over 300 g of cooked dish.
    expected_kcal = (rice["per_100g"]["kcal"] + ghee["per_100g"]["kcal"] / 10) / 3
    assert dish["per_100g"]["kcal"] == pytest.approx(expected_kcal, abs=0.05)
    assert dish["per_100g"]["fat_g"] == pytest.approx(
        (rice["per_100g"]["fat_g"] + ghee["per_100g"]["fat_g"] / 10) / 3, abs=0.005
    )
    assert dish["diet_class"] == "vegetarian"  # ghee
    assert dish["allergens"] == ["milk"]
    assert (dish["serving_unit"], dish["serving_size_g"]) == ("serving", 150)
    assert (dish["source"], dish["kind"], dish["preparation"]) == (
        "Your recipe",
        "recipe",
        "cooked",
    )
    expected_cost = (rice["cost"]["per_100g_inr"] + ghee["cost"]["per_100g_inr"] / 10) / 3
    assert dish["cost"]["per_100g_inr"] == pytest.approx(expected_cost, abs=0.01)
    assert dish["cost"]["basis"] == "Sum of the ingredients' estimated prices"
    assert [row["quantity_g"] for row in dish["recipe"]["ingredients"]] == [100, 10]


def test_recipe_follows_changes_to_its_ingredients(
    client: TestClient, token: str, db_session: Session
) -> None:
    bar = create(client, token, "custom", PROTEIN_BAR)
    inner = create(
        client,
        token,
        "recipes",
        recipe_body((bar["id"], 100), name="Bar crumble", total_yield_g=100, servings=1),
    )
    outer = create(
        client,
        token,
        "recipes",
        recipe_body((inner["id"], 100), name="Bar bowl", total_yield_g=200, servings=1),
    )
    assert outer["per_100g"]["kcal"] == 212.5

    lighter = {
        **PROTEIN_BAR,
        "per_100g": {**PROTEIN_BAR["per_100g"], "fat_g": 5, "kcal": 335},
    }
    response = client.put(f"{FOODS}/custom/{bar['id']}", json=lighter, headers=bearer(token))
    assert response.status_code == 200, response.text

    for dish, kcal in ((inner, 335), (outer, 167.5)):
        refreshed = client.get(f"{FOODS}/{dish['id']}", headers=bearer(token)).json()
        assert refreshed["per_100g"]["kcal"] == kcal

    # An ingredient in use cannot be deleted.
    response = client.delete(f"{FOODS}/custom/{bar['id']}", headers=bearer(token))
    assert response.status_code == 409
    assert "Bar crumble" in response.json()["error"]["message"]
    assert client.delete(f"{FOODS}/recipes/{inner['id']}", headers=bearer(token)).status_code == 409
    assert client.delete(f"{FOODS}/recipes/{outer['id']}", headers=bearer(token)).status_code == 204
    assert client.delete(f"{FOODS}/recipes/{inner['id']}", headers=bearer(token)).status_code == 204
    assert client.delete(f"{FOODS}/custom/{bar['id']}", headers=bearer(token)).status_code == 204


def test_recipes_cannot_contain_themselves(
    client: TestClient, token: str, db_session: Session
) -> None:
    rice = food_id(db_session, "ifct-a015")
    inner = create(client, token, "recipes", recipe_body((rice, 100), name="Plain rice"))
    outer = create(client, token, "recipes", recipe_body((inner["id"], 300), name="Rice bowl"))

    for ingredient, message in (
        (inner["id"], "cannot contain itself"),
        (outer["id"], "already uses"),
    ):
        body = recipe_body((ingredient, 100), name="Plain rice")
        response = client.put(f"{FOODS}/recipes/{inner['id']}", json=body, headers=bearer(token))
        assert response.status_code == 422
        assert message in field_errors(response)["body.ingredients.0.food_id"]


@pytest.mark.parametrize(
    ("overrides", "field"),
    [
        ({"total_yield_g": 1200}, "total_yield_g"),  # more than 10 × 110 g
        ({"total_yield_g": 30}, "total_yield_g"),  # denser than pure fat
        ({"servings": 0}, "servings"),
        ({"ingredients": []}, "ingredients"),
    ],
)
def test_recipe_validation(
    client: TestClient,
    token: str,
    db_session: Session,
    overrides: dict[str, Any],
    field: str,
) -> None:
    body = recipe_body(
        (food_id(db_session, "ifct-a015"), 100), (food_id(db_session, "ifct-t013"), 10)
    )
    response = client.post(f"{FOODS}/recipes", json={**body, **overrides}, headers=bearer(token))
    assert response.status_code == 422
    assert f"body.{field}" in field_errors(response), field_errors(response)


def test_recipe_ingredients_are_listed_once(
    client: TestClient, token: str, db_session: Session
) -> None:
    rice = food_id(db_session, "ifct-a015")
    response = client.post(
        f"{FOODS}/recipes", json=recipe_body((rice, 100), (rice, 50)), headers=bearer(token)
    )
    assert response.status_code == 422
    assert "body.ingredients" in field_errors(response)


def test_updating_a_recipe_keeps_unchanged_ingredient_rows(
    client: TestClient, token: str, db_session: Session
) -> None:
    rice, ghee = food_id(db_session, "ifct-a015"), food_id(db_session, "ifct-t013")
    dish = create(client, token, "recipes", recipe_body((rice, 100), (ghee, 10)))
    body = recipe_body((ghee, 5), (rice, 120), total_yield_g=350, servings=1)
    response = client.put(f"{FOODS}/recipes/{dish['id']}", json=body, headers=bearer(token))
    assert response.status_code == 200, response.text
    updated = response.json()
    assert [(row["food_id"], row["quantity_g"]) for row in updated["recipe"]["ingredients"]] == [
        (ghee, 5),
        (rice, 120),
    ]
    assert updated["serving_size_g"] == 350


def test_deleting_a_food_removes_it_from_your_likes(client: TestClient, token: str) -> None:
    bar = create(client, token, "custom", PROTEIN_BAR)
    profile = {**VALID_PROFILE, "preferred_food_ids": [bar["id"]]}
    assert client.put("/api/v1/profile", json=profile, headers=bearer(token)).status_code == 200

    assert client.delete(f"{FOODS}/custom/{bar['id']}", headers=bearer(token)).status_code == 204

    saved = client.get("/api/v1/profile", headers=bearer(token)).json()
    assert saved["preferred_foods"] == []


# --- Calculator --------------------------------------------------------------------------


def test_calculator_multiplies_composition_by_grams(
    client: TestClient, token: str, db_session: Session
) -> None:
    rice_id = food_id(db_session, "ifct-a015")
    dish_id = food_id(db_session, "dish-rice-white-cooked")
    rice = client.get(f"{FOODS}/{rice_id}", headers=bearer(token)).json()
    dish = client.get(f"{FOODS}/{dish_id}", headers=bearer(token)).json()

    response = client.post(
        CALCULATOR,
        json={
            "items": [{"food_id": rice_id, "quantity_g": 50}, {"food_id": dish_id, "servings": 1}]
        },
        headers=bearer(token),
    )

    assert response.status_code == 200, response.text
    result = response.json()
    raw, cooked = result["items"]
    assert raw["nutrients"]["kcal"] == pytest.approx(rice["per_100g"]["kcal"] / 2, abs=0.05)
    assert raw["nutrients"]["protein_g"] == pytest.approx(3.97)
    assert raw["cost"] == {"is_estimate": True, "inr": 2.75, "basis": PRICE_BASIS}
    assert raw["food"]["source"] == "IFCT 2017 (ICMR-NIN)" and raw["source_ref"] == "A015"
    assert (cooked["quantity_g"], cooked["servings"]) == (dish["serving_size_g"], 1)
    assert cooked["nutrients"]["kcal"] == pytest.approx(
        dish["per_100g"]["kcal"] * dish["serving_size_g"] / 100, abs=0.05
    )
    assert result["total"]["kcal"] == pytest.approx(
        raw["nutrients"]["kcal"] + cooked["nutrients"]["kcal"], abs=0.01
    )
    assert result["total_cost_inr"] == pytest.approx(raw["cost"]["inr"] + cooked["cost"]["inr"])
    assert result["incomplete_nutrients"] == []
    assert result["unpriced_food_ids"] == []


def test_calculator_reports_missing_values_and_prices(
    client: TestClient, token: str, db_session: Session
) -> None:
    plain = {**PROTEIN_BAR, "price_inr": None, "price_quantity_g": None}
    plain["per_100g"] = {k: v for k, v in PROTEIN_BAR["per_100g"].items() if k != "sodium_mg"}
    bar = create(client, token, "custom", plain)
    rice = food_id(db_session, "ifct-a015")

    response = client.post(
        CALCULATOR,
        json={
            "items": [{"food_id": bar["id"], "servings": 2}, {"food_id": rice, "quantity_g": 100}]
        },
        headers=bearer(token),
    )

    result = response.json()
    assert result["items"][0]["quantity_g"] == 120
    assert result["items"][0]["nutrients"]["sodium_mg"] is None
    assert result["incomplete_nutrients"] == ["sodium_mg", "calcium_mg", "iron_mg"]
    assert result["total"]["sodium_mg"] == result["items"][1]["nutrients"]["sodium_mg"]
    assert result["unpriced_food_ids"] == [bar["id"]]
    assert result["total_cost_inr"] == 5.5


@pytest.mark.parametrize(
    ("item", "field"),
    [
        ({"quantity_g": 100, "servings": 1}, "items.0.servings"),
        ({}, "items.0.servings"),
        ({"quantity_g": 0}, "items.0.quantity_g"),
        ({"quantity_g": 6000}, "items.0.quantity_g"),
    ],
)
def test_calculator_validation(
    client: TestClient, token: str, db_session: Session, item: dict[str, Any], field: str
) -> None:
    body = {"items": [{"food_id": food_id(db_session, "ifct-a015"), **item}]}
    response = client.post(CALCULATOR, json=body, headers=bearer(token))
    assert response.status_code == 422
    assert f"body.{field}" in field_errors(response), field_errors(response)


def test_calculator_needs_known_foods(client: TestClient, token: str) -> None:
    response = client.post(
        CALCULATOR, json={"items": [{"food_id": 999999, "quantity_g": 10}]}, headers=bearer(token)
    )
    assert response.status_code == 422
    assert "body.items.0.food_id" in field_errors(response)
    empty = client.post(CALCULATOR, json={"items": []}, headers=bearer(token))
    assert empty.status_code == 422
