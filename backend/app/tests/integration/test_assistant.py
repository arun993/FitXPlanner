"""The AI assistant against a fake OpenAI-compatible provider: grounding in the user's data
and the food database, history, limits, provider failures, validation, the key staying on
the server, and data isolation. No test reaches a real provider."""

import json
import logging
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import httpx2
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database.seed_foods import seed_foods
from app.models import ChatMessage, FoodItem
from app.services import assistant_service
from app.services.ai_client import AIClient, get_ai_client
from app.services.assistant_context import keywords
from app.tests.integration.helpers import VALID_PROFILE, bearer, field_errors, register, start_guest

ASSISTANT = "/api/v1/assistant"
SECRET = "sk-test-not-a-real-key-123"
DAY = "2025-06-02"

Reply = str | Callable[[httpx2.Request], httpx2.Response]


@dataclass
class FakeProvider:
    requests: list[dict[str, Any]] = field(default_factory=list)
    headers: list[httpx2.Headers] = field(default_factory=list)
    replies: deque[Reply] = field(default_factory=deque)

    def handle(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(json.loads(request.content))
        self.headers.append(request.headers)
        reply = self.replies.popleft() if self.replies else "Eat more dal."
        if callable(reply):
            return reply(request)
        return httpx2.Response(
            200,
            json={
                "model": "fake-model-1",
                "choices": [{"message": {"role": "assistant", "content": reply}}],
                "usage": {"prompt_tokens": 900, "completion_tokens": 80},
            },
        )

    @property
    def last(self) -> dict[str, Any]:
        return self.requests[-1]

    def data(self, index: int = -1) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        """USER DATA and FOOD DATA sent with a request."""
        context = self.requests[index]["messages"][1]["content"]
        user_part, food_part = context.split("\n\nFOOD DATA")
        return (
            json.loads(user_part.removeprefix("USER DATA (JSON): ")),
            json.loads(food_part.split("): ", 1)[1]),
        )


def configured_settings(**changes: Any) -> Settings:
    return get_settings().model_copy(
        update={"ai_api_key": SecretStr(SECRET), "ai_model": "gpt-test", **changes}
    )


@pytest.fixture
def provider(app: FastAPI) -> FakeProvider:
    fake = FakeProvider()
    settings = configured_settings()
    app.dependency_overrides[get_ai_client] = lambda: AIClient(
        settings, transport=httpx2.MockTransport(fake.handle)
    )
    return fake


@pytest.fixture
def seeded(db_session: Session) -> None:
    seed_foods(db_session)


@pytest.fixture
def guest(client: TestClient, seeded: None) -> str:
    return start_guest(client)  # vegetarian, ₹150 a day


def ask(client: TestClient, token: str, message: str, **extra: Any):  # noqa: ANN201
    return client.post(
        f"{ASSISTANT}/chat", json={"message": message, **extra}, headers=bearer(token)
    )


def food(db: Session, slug: str) -> FoodItem:
    found = db.scalar(select(FoodItem).where(FoodItem.slug == slug))
    assert found is not None
    return found


# --- Set-up and access ---------------------------------------------------------------------


def test_the_assistant_needs_sign_in(client: TestClient) -> None:
    assert client.get(f"{ASSISTANT}/status").status_code == 401
    assert client.post(f"{ASSISTANT}/chat", json={"message": "hi"}).status_code == 401
    assert client.get(f"{ASSISTANT}/history").status_code == 401


def test_without_a_key_the_assistant_says_it_is_not_set_up(
    client: TestClient, guest: str, db_session: Session
) -> None:
    status = client.get(f"{ASSISTANT}/status", headers=bearer(guest)).json()
    assert (status["configured"], status["model"]) == (False, None)
    assert status["limits"] == {
        "hourly_limit": 5,
        "hourly_remaining": 5,
        "daily_limit": 20,
        "daily_remaining": 20,
    }
    assert "not medical diagnosis" in status["disclaimer"]

    response = ask(client, guest, "How much protein do I need?")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "assistant_not_configured"
    assert "AI_API_KEY" in response.json()["error"]["message"]
    assert db_session.scalars(select(ChatMessage)).all() == []


def test_accounts_get_more_questions_than_guests(
    client: TestClient, seeded: None, provider: FakeProvider
) -> None:
    token = register(client)
    client.put("/api/v1/profile", json=VALID_PROFILE, headers=bearer(token))
    status = client.get(f"{ASSISTANT}/status", headers=bearer(token)).json()
    assert (status["configured"], status["model"]) == (True, "gpt-test")
    assert (status["limits"]["hourly_limit"], status["limits"]["daily_limit"]) == (20, 100)
    assert status["max_message_chars"] == 2000


# --- Grounding -----------------------------------------------------------------------------


def test_the_model_gets_the_rules_the_users_data_and_foods_from_the_database(
    client: TestClient, guest: str, provider: FakeProvider, db_session: Session
) -> None:
    provider.replies.append(
        "Try soya chunks instead of paneer: 30 g gives about 15 g protein for about ₹5."
    )
    response = ask(client, guest, "Suggest an alternative to paneer within ₹100", today=DAY)
    assert response.status_code == 200, response.text
    body = response.json()

    sent = provider.last
    assert (sent["model"], sent["max_tokens"], sent["temperature"]) == ("gpt-test", 700, 0.4)
    assert provider.headers[-1]["authorization"] == f"Bearer {SECRET}"
    rules = sent["messages"][0]
    assert rules["role"] == "system"
    assert "never a medical diagnosis" in rules["content"]
    assert "use only the numbers in USER DATA and FOOD DATA" in rules["content"]
    assert sent["messages"][-1] == {
        "role": "user",
        "content": "Suggest an alternative to paneer within ₹100",
    }

    user_data, food_data = provider.data()
    analysis = client.get("/api/v1/calculator/body-analysis", headers=bearer(guest)).json()
    assert user_data["profile"]["diet"] == "vegetarian"
    assert user_data["profile"]["daily_food_budget_inr"] == 150
    assert user_data["targets"]["calories_kcal"] == analysis["calorie_target_kcal"]
    assert user_data["targets"]["protein_g"] == analysis["macros"]["protein_g"]
    assert user_data["today"]["date"] == DAY
    assert user_data["today"]["eaten"]["kcal"] == 0

    paneer = food(db_session, "ifct-l003")
    by_name = {row["name"]: row for row in food_data}
    facts = by_name[paneer.name]  # named in the question
    assert facts["per_100g"] == {
        "kcal": paneer.kcal_per_100g,
        "protein_g": paneer.protein_per_100g,
        "carbs_g": paneer.carbs_per_100g,
        "fat_g": paneer.fat_per_100g,
        "fibre_g": paneer.fibre_per_100g,
    }
    assert facts["estimated_cost_inr_per_100g"] == 44
    assert facts["fits_your_diet_and_allergies"] is True
    assert facts["source"] == paneer.source
    # Then the best protein for the money the user can eat.
    assert any(name.startswith("Soya chunks") for name in by_name)

    assert body["reply"]["content"].startswith("Try soya chunks instead of paneer")
    assert body["message"]["content"] == "Suggest an alternative to paneer within ₹100"
    mentioned = {row["name"]: row for row in body["foods"]}
    assert set(mentioned) >= {paneer.name}
    assert any(name.startswith("Soya chunks") for name in mentioned)
    assert mentioned[paneer.name]["per_serving"]["kcal"] == pytest.approx(
        paneer.kcal_per_100g * paneer.serving_size_g / 100, abs=0.1
    )
    assert body["used"][:2] == ["your profile and targets", "today's food diary"]
    assert body["used"][-1] == f"{len(food_data)} foods from the database"
    assert body["limits"]["hourly_remaining"] == 4


def test_plans_diary_and_check_ins_are_part_of_the_context(
    client: TestClient, guest: str, provider: FakeProvider, db_session: Session
) -> None:
    plan = client.post("/api/v1/diet/generate", json={"seed": 1}, headers=bearer(guest)).json()
    meals = [
        {
            "meal_type": meal["meal_type"],
            "items": [
                {"food_id": r["food"]["id"], "quantity_g": r["quantity_g"]} for r in meal["items"]
            ],
        }
        for meal in plan["meals"]
    ]
    client.put(
        f"/api/v1/diet/{plan['id']}",
        json={"name": plan["name"], "status": "saved", "is_active": True, "meals": meals},
        headers=bearer(guest),
    )
    rice = food(db_session, "dish-rice-white-cooked")
    client.post(
        "/api/v1/diary",
        json={"entry_date": DAY, "meal_type": "lunch", "food_id": rice.id, "quantity_g": 200},
        headers=bearer(guest),
    )
    client.post(
        "/api/v1/progress", json={"recorded_on": DAY, "weight_kg": 52}, headers=bearer(guest)
    )

    assert ask(client, guest, "Why am I not gaining weight?", today=DAY).status_code == 200
    user_data, _ = provider.data()
    assert user_data["diet_plan"]["name"] == plan["name"]
    assert len(user_data["diet_plan"]["meals"]) == 5
    assert user_data["today"]["foods"] == ["lunch: Rice, white, cooked, 200 g"]
    assert user_data["last_7_days"]["days_logged"] == 1
    assert user_data["weight_check_ins"]["latest_check_in"] == {"date": DAY, "kg": 52}
    assert "workout_plan" not in user_data

    # Without today's date, the diary is left out.
    ask(client, guest, "What is a good workout split?")
    user_data, _ = provider.data()
    assert "today" not in user_data and "diet_plan" in user_data


def test_keywords_leave_out_words_that_do_not_name_foods() -> None:
    assert keywords("Suggest an alternative to paneer within ₹100") == ["paneer"]
    assert keywords("How can I complete my protein target within ₹100?") == []
    assert keywords("Mujhe chana aur dal kitna chahiye?") == ["chana", "dal"]
    assert keywords("rajma rajma RAJMA and poha") == ["rajma", "poha"]


# --- Conversation and history --------------------------------------------------------------


def test_the_conversation_is_kept_and_sent_back_with_new_questions(
    client: TestClient, guest: str, provider: FakeProvider
) -> None:
    provider.replies.extend(["Aim for about 1.6 g per kg.", "x" * 2000, "Sure."])
    ask(client, guest, "How much protein do I need?")
    ask(client, guest, "Give me a long answer")
    ask(client, guest, "And on rest days?")

    history = provider.last["messages"][2:]
    assert [m["role"] for m in history] == ["user", "assistant", "user", "assistant", "user"]
    assert history[1]["content"] == "Aim for about 1.6 g per kg."
    assert history[3]["content"] == "x" * assistant_service.HISTORY_TURN_CHARS + "…"
    assert history[-1]["content"] == "And on rest days?"

    items = client.get(f"{ASSISTANT}/history", headers=bearer(guest)).json()["items"]
    assert [(m["role"], m["content"][:12]) for m in items] == [
        ("user", "How much pro"),
        ("assistant", "Aim for abou"),
        ("user", "Give me a lo"),
        ("assistant", "xxxxxxxxxxxx"),
        ("user", "And on rest "),
        ("assistant", "Sure."),
    ]
    last_two = client.get(
        f"{ASSISTANT}/history", params={"limit": 2}, headers=bearer(guest)
    ).json()["items"]
    assert [m["content"] for m in last_two] == ["And on rest days?", "Sure."]


def test_deleting_the_conversation_keeps_the_count(
    client: TestClient, guest: str, provider: FakeProvider, db_session: Session
) -> None:
    ask(client, guest, "How much protein do I need?")
    ask(client, guest, "And fibre?")
    assert client.delete(f"{ASSISTANT}/history", headers=bearer(guest)).status_code == 204

    assert client.get(f"{ASSISTANT}/history", headers=bearer(guest)).json()["items"] == []
    rows = db_session.scalars(select(ChatMessage)).all()
    assert [(row.role.value, row.content) for row in rows] == [("user", ""), ("user", "")]
    status = client.get(f"{ASSISTANT}/status", headers=bearer(guest)).json()
    assert status["limits"]["hourly_remaining"] == 3
    # A new question starts a fresh conversation.
    ask(client, guest, "Hello")
    assert [m["role"] for m in provider.last["messages"][2:]] == ["user"]


def test_old_messages_are_dropped(
    client: TestClient,
    guest: str,
    provider: FakeProvider,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(assistant_service, "KEEP_MESSAGES", 4)
    for question in ("one", "two", "three"):
        ask(client, guest, question)
    kept = db_session.scalars(select(ChatMessage).order_by(ChatMessage.id)).all()
    assert [row.content for row in kept if row.role.value == "user"] == ["two", "three"]


# --- Limits --------------------------------------------------------------------------------


def test_hourly_and_daily_limits(
    client: TestClient, app: FastAPI, guest: str, provider: FakeProvider
) -> None:
    app.dependency_overrides[get_settings] = lambda: configured_settings(
        ai_guest_hourly_request_limit=2, ai_guest_daily_request_limit=3
    )
    assert ask(client, guest, "one").status_code == 200
    assert ask(client, guest, "two").status_code == 200
    response = ask(client, guest, "three")
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "rate_limited"
    assert "2 questions in the last hour" in response.json()["error"]["message"]
    assert 3500 <= int(response.headers["Retry-After"]) <= 3600
    assert len(provider.requests) == 2

    app.dependency_overrides[get_settings] = lambda: configured_settings(
        ai_guest_hourly_request_limit=10, ai_guest_daily_request_limit=2
    )
    response = ask(client, guest, "three")
    assert response.status_code == 429
    assert "2 questions today" in response.json()["error"]["message"]


def test_a_burst_of_questions_is_slowed_down(
    client: TestClient, guest: str, provider: FakeProvider, app: FastAPI
) -> None:
    app.dependency_overrides[get_settings] = lambda: configured_settings(
        ai_guest_hourly_request_limit=50, ai_guest_daily_request_limit=50
    )
    for index in range(assistant_service.BURST.max_events):
        assert ask(client, guest, f"question {index}").status_code == 200
    response = ask(client, guest, "one more")
    assert response.status_code == 429
    assert response.json()["error"]["message"].startswith("That was a lot of questions")


# --- Provider failures ---------------------------------------------------------------------


def _raise(error: Exception) -> Callable[[httpx2.Request], httpx2.Response]:
    def handler(_: httpx2.Request) -> httpx2.Response:
        raise error

    return handler


@pytest.mark.parametrize(
    ("reply", "kind"),
    [
        (_raise(httpx2.ReadTimeout("slow")), "timeout"),
        (_raise(httpx2.ConnectError("refused")), "unavailable"),
        (lambda _: httpx2.Response(500, json={"error": "boom"}), "unavailable"),
        (lambda _: httpx2.Response(503, text="down"), "unavailable"),
        (lambda _: httpx2.Response(429, json={"error": "slow down"}), "busy"),
        (lambda _: httpx2.Response(401, json={"error": "bad key"}), "rejected"),
        (lambda _: httpx2.Response(404, json={"error": "no such model"}), "rejected"),
        (lambda _: httpx2.Response(200, text="not json"), "bad_response"),
        (lambda _: httpx2.Response(200, json={"choices": []}), "bad_response"),
        (
            lambda _: httpx2.Response(200, json={"choices": [{"message": {"content": "  "}}]}),
            "bad_response",
        ),
    ],
)
def test_provider_failures_become_clear_messages_and_cost_nothing(
    client: TestClient,
    guest: str,
    provider: FakeProvider,
    db_session: Session,
    reply: Reply,
    kind: str,
) -> None:
    provider.replies.append(reply)
    response = ask(client, guest, "How much protein do I need?")
    assert response.status_code == 503
    error = response.json()["error"]
    assert error["code"] == "assistant_unavailable"
    assert error["message"] == assistant_service.PROVIDER_MESSAGES[kind]
    assert db_session.scalars(select(ChatMessage)).all() == []
    status = client.get(f"{ASSISTANT}/status", headers=bearer(guest)).json()
    assert status["limits"]["hourly_remaining"] == 5


# --- Validation, secrets and isolation -----------------------------------------------------


@pytest.mark.parametrize(
    ("body", "field", "message"),
    [
        ({"message": ""}, "body.message", None),
        ({"message": "   "}, "body.message", "Type a question first"),
        ({"message": "x" * 2001}, "body.message", "Keep questions to 2,000 characters or fewer."),
        ({"message": "hi", "today": "1999-01-01"}, "body.today", None),
        ({"message": "hi", "model": "gpt-5"}, "body.model", None),
    ],
)
def test_question_validation(
    client: TestClient,
    guest: str,
    provider: FakeProvider,
    body: dict[str, Any],
    field: str,
    message: str | None,
) -> None:
    response = client.post(f"{ASSISTANT}/chat", json=body, headers=bearer(guest))
    assert response.status_code == 422
    errors = field_errors(response)
    assert field in errors
    if message:
        assert errors[field] == message
    assert provider.requests == []


def test_the_key_never_leaves_the_server(
    client: TestClient, guest: str, provider: FakeProvider, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    provider.replies.extend(["Fine.", lambda _: httpx2.Response(401, json={"error": "bad"})])
    bodies = [
        client.get(f"{ASSISTANT}/status", headers=bearer(guest)).text,
        ask(client, guest, "hi").text,
        ask(client, guest, "hi again").text,
        client.get(f"{ASSISTANT}/history", headers=bearer(guest)).text,
        client.get("/api/v1/health").text,
    ]
    assert all(SECRET not in text for text in bodies)
    assert SECRET not in caplog.text
    assert "AI provider answered 401" in caplog.text


def test_conversations_are_private(client: TestClient, guest: str, provider: FakeProvider) -> None:
    ask(client, guest, "My secret question")
    other = start_guest(client)
    assert client.get(f"{ASSISTANT}/history", headers=bearer(other)).json()["items"] == []
    ask(client, other, "Hello")
    assert [m["content"] for m in provider.last["messages"][2:]] == ["Hello"]
    assert client.delete(f"{ASSISTANT}/history", headers=bearer(other)).status_code == 204
    mine = client.get(f"{ASSISTANT}/history", headers=bearer(guest)).json()["items"]
    assert mine[0]["content"] == "My secret question"
