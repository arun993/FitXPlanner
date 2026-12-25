"""/calculator/body-analysis. Expected numbers are worked out by hand from the equations."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.tests.integration.helpers import (
    VALID_PROFILE,
    bearer,
    field_errors,
    register,
    start_guest,
)

URL = "/api/v1/calculator/body-analysis"

# Male, 25 y, 175 cm, 70 kg, moderately active, maintenance (the engine's reference adult).
REFERENCE_ADULT: dict[str, Any] = {
    "age": 25,
    "gender": "male",
    "height_cm": 175,
    "current_weight_kg": 70,
    "target_weight_kg": 70,
    "activity_level": "moderately_active",
    "fitness_goal": "weight_maintenance",
}


MEDICAL = {"has_medical_condition": True, "fitness_goal": "muscle_building"}
PREGNANT = {"gender": "female", "is_pregnant_or_breastfeeding": True, "fitness_goal": "weight_loss"}


def codes(body: dict) -> set[str]:
    return {advisory["code"] for advisory in body["advisories"]}


def put_profile(client: TestClient, token: str, **changes: object) -> None:
    response = client.put(
        "/api/v1/profile", json={**VALID_PROFILE, **changes}, headers=bearer(token)
    )
    assert response.status_code == 200, response.text


def test_analysis_needs_sign_in(client: TestClient) -> None:
    assert client.get(URL).status_code == 401
    assert client.post(URL, json=REFERENCE_ADULT).status_code == 401


def test_post_analyses_the_given_values(client: TestClient) -> None:
    response = client.post(URL, json=REFERENCE_ADULT, headers=bearer(register(client)))

    assert response.status_code == 200
    body = response.json()
    assert body["bmi"] == {
        "value": 22.9,
        "who_category": "normal",
        "asian_indian_category": "normal",
        "healthy_weight_min_kg": 56.7,
        "healthy_weight_max_kg": 76.3,
    }
    # BMR 10×70 + 6.25×175 − 5×25 + 5 = 1673.75; TDEE × 1.55 = 2594.3; target rounds to 2590
    assert (body["bmr_kcal"], body["tdee_kcal"], body["calorie_target_kcal"]) == (1674, 2594, 2590)
    assert body["activity_factor"] == 1.55
    assert body["macros"]["protein_g"] == 84  # 1.2 g/kg × 70 kg
    assert (body["macros"]["fat_g"], body["macros"]["carbs_g"], body["macros"]["fibre_g"]) == (
        72,
        402,
        36,
    )
    assert body["weeks_to_target"] == 0
    assert body["conservative_mode"] is False
    assert body["bmr_katch_mcardle_kcal"] is None
    assert [step["key"] for step in body["steps"]] == [
        "bmi",
        "bmr",
        "tdee",
        "calorie_target",
        "protein",
        "fat",
        "carbs",
        "fibre",
    ]
    assert body["steps"][1]["formula"] == "10 × 70.0 + 6.25 × 175.0 − 5 × 25 + 5 = 1,674"
    assert {"estimate", "bmi_limitations"} <= codes(body)
    assert len(body["references"]) >= 5


def test_get_analyses_the_saved_profile(client: TestClient) -> None:
    token = register(client)
    put_profile(client, token)  # male, 24 y, 175 cm, 82 kg → 76 kg, moderately active, 22 % fat

    body = client.get(URL, headers=bearer(token)).json()

    # BMR 820 + 1093.75 − 120 + 5 = 1798.75; TDEE × 1.55 = 2788.1; deficit capped at 500
    assert (body["bmr_kcal"], body["tdee_kcal"], body["calorie_target_kcal"]) == (1799, 2788, 2290)
    assert body["calorie_adjustment_kcal"] == -498
    assert body["bmr_katch_mcardle_kcal"] == 1752  # 370 + 21.6 × 63.96 kg lean mass = 1751.5
    # BMI 26.8 > 25: protein uses 76.6 kg (BMI 25 at 175 cm); 1.8 × 76.6 = 137.8
    assert body["macros"]["protein_g"] == 138
    assert body["macros"]["protein_reference_weight_kg"] == 76.6
    assert body["bmi"]["asian_indian_category"] == "obese"  # 26.8 ≥ 25
    assert body["bmi"]["who_category"] == "overweight"
    assert body["expected_weekly_change_kg"] == -0.45
    assert body["weeks_to_target"] == 14  # 6 kg ÷ 0.45 kg a week


def test_the_guest_sample_profile_gets_real_targets(client: TestClient) -> None:
    body = client.get(URL, headers=bearer(start_guest(client))).json()

    # Female, 21 y, 160 cm, 52 kg, lightly active, weight gain:
    # BMR 520 + 1000 − 105 − 161 = 1254; TDEE × 1.375 = 1724.3; +15 % surplus = 1982.9 → 1980
    assert (body["bmr_kcal"], body["tdee_kcal"], body["calorie_target_kcal"]) == (1254, 1724, 1980)
    assert body["macros"]["protein_g"] == 83  # 1.6 g/kg × 52 kg
    assert body["weeks_to_target"] == 18  # 4 kg at 0.23 kg a week


def test_get_follows_profile_changes(client: TestClient) -> None:
    token = register(client)
    put_profile(client, token)
    before = client.get(URL, headers=bearer(token)).json()["calorie_target_kcal"]

    put_profile(client, token, activity_level="sedentary")

    after = client.get(URL, headers=bearer(token)).json()["calorie_target_kcal"]
    assert after < before


def test_get_before_onboarding(client: TestClient) -> None:
    response = client.get(URL, headers=bearer(register(client)))

    assert response.status_code == 404
    assert response.json()["error"]["message"] == "Set up your profile to see your body analysis."


@pytest.mark.parametrize(
    ("changes", "code", "target"),
    [
        # BMR 700 + 1093.75 − 80 + 5 = 1718.75; × 1.55 = 2664 → 2660 (no deficit under 18)
        ({"age": 16, "fitness_goal": "weight_loss", "target_weight_kg": 65}, "minor", 2660),
        (
            {
                "gender": "female",
                "is_pregnant_or_breastfeeding": True,
                "fitness_goal": "weight_loss",
            },
            "pregnancy",
            None,
        ),
        (
            {"has_medical_condition": True, "fitness_goal": "muscle_building"},
            "medical_condition",
            2590,
        ),
    ],
)
def test_safety_cases_stay_at_maintenance(
    client: TestClient, changes: dict, code: str, target: int | None
) -> None:
    response = client.post(
        URL, json={**REFERENCE_ADULT, **changes}, headers=bearer(register(client))
    )

    body = response.json()
    assert body["conservative_mode"] is True
    assert body["calorie_adjustment_kcal"] == body["calorie_target_kcal"] - body["tdee_kcal"]
    assert abs(body["calorie_adjustment_kcal"]) < 10  # maintenance, up to rounding
    if target is not None:
        assert body["calorie_target_kcal"] == target
    important = [a for a in body["advisories"] if a["severity"] == "important"]
    assert code in {advisory["code"] for advisory in important}


def test_under_18_bmi_is_not_classified(client: TestClient) -> None:
    body = client.post(
        URL, json={**REFERENCE_ADULT, "age": 16}, headers=bearer(register(client))
    ).json()

    assert body["bmi"]["who_category"] is None
    assert body["bmi"]["asian_indian_category"] is None
    assert "bmi_minor" in codes(body)


def test_target_below_the_healthy_range_is_flagged(client: TestClient) -> None:
    body = client.post(
        URL,
        json={**REFERENCE_ADULT, "fitness_goal": "weight_loss", "target_weight_kg": 52},
        headers=bearer(register(client)),
    ).json()

    assert "target_below_healthy_range" in codes(body)  # 175 cm: healthy range starts at 56.7 kg


def test_special_diets_get_notes_from_post_and_profile(client: TestClient) -> None:
    token = register(client)
    vegan = client.post(
        URL, json={**REFERENCE_ADULT, "diet_preference": "vegan"}, headers=bearer(token)
    ).json()
    assert {"vegan_b12", "dairy_free_calcium"} <= codes(vegan)

    put_profile(client, token, allergies=["milk", "peanut"])
    saved = client.get(URL, headers=bearer(token)).json()
    assert {"allergies", "dairy_free_calcium"} <= codes(saved)


@pytest.mark.parametrize(
    ("changes", "field"),
    [
        ({"age": 12}, "body.age"),
        ({"current_weight_kg": 400}, "body.current_weight_kg"),
        ({"activity_level": "couch"}, "body.activity_level"),
        ({"allergies": ["pollen"]}, "body.allergies.0"),
        ({"weight_kg": 70}, "body.weight_kg"),  # unknown field
    ],
)
def test_post_validates_input(client: TestClient, changes: dict, field: str) -> None:
    response = client.post(
        URL, json={**REFERENCE_ADULT, **changes}, headers=bearer(register(client))
    )

    assert response.status_code == 422
    assert field in field_errors(response)


def test_post_does_not_touch_the_saved_profile(client: TestClient) -> None:
    token = register(client)
    put_profile(client, token)

    client.post(URL, json={**REFERENCE_ADULT, "age": 60}, headers=bearer(token))

    assert client.get("/api/v1/profile", headers=bearer(token)).json()["age"] == 24
