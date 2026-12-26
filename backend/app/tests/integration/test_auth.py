"""Registration, sign-in, token checks, rate limits, password change and sign-out everywhere."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import create_access_token
from app.models import User
from app.tests.integration.helpers import PASSWORD, bearer, field_errors, login, me, register


def test_register_returns_a_working_token(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={"full_name": "  Asha Rao ", "email": "asha@example.com", "password": PASSWORD},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == get_settings().access_token_expire_minutes * 60
    account = me(client, body["access_token"])
    assert account == {
        "id": account["id"],
        "email": "asha@example.com",
        "full_name": "Asha Rao",
        "is_guest": False,
        "has_profile": False,
        "guest_expires_at": None,
    }


def test_password_is_stored_only_as_an_argon2_hash(client: TestClient, db_session: Session) -> None:
    register(client)

    user = db_session.scalars(select(User)).one()
    assert user.password_hash is not None
    assert user.password_hash.startswith("$argon2id$")
    assert PASSWORD not in user.password_hash


def test_emails_are_case_insensitive_and_unique(client: TestClient) -> None:
    register(client, email=" Asha@Example.COM ")

    response = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Other", "email": "asha@example.com", "password": PASSWORD},
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"
    assert field_errors(response) == {"body.email": "An account with this email already exists."}
    assert login(client, "ASHA@example.com").status_code == 200


@pytest.mark.parametrize(
    ("changes", "field"),
    [
        ({"password": "short12"}, "body.password"),
        ({"password": "x" * 129}, "body.password"),
        ({"email": "asha@"}, "body.email"),
        ({"full_name": " A "}, "body.full_name"),
        ({"is_admin": True}, "body.is_admin"),
    ],
)
def test_register_validates_input(client: TestClient, changes: dict, field: str) -> None:
    body = {"full_name": "Asha Rao", "email": "asha@example.com", "password": PASSWORD, **changes}

    response = client.post("/api/v1/auth/register", json=body)

    assert response.status_code == 422
    assert field in field_errors(response)


def test_login_returns_a_token(client: TestClient) -> None:
    register(client)

    response = login(client, "asha@example.com")

    assert response.status_code == 200
    assert me(client, response.json()["access_token"])["email"] == "asha@example.com"


def test_login_does_not_reveal_whether_an_email_is_registered(client: TestClient) -> None:
    register(client)

    wrong_password = login(client, "asha@example.com", "not the password")
    unknown_email = login(client, "nobody@example.com", "not the password")

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()
    assert wrong_password.json()["error"]["message"] == "Incorrect email or password."


def test_swagger_token_endpoint_accepts_the_oauth2_form(client: TestClient) -> None:
    register(client)

    response = client.post(
        "/api/v1/auth/token", data={"username": "asha@example.com", "password": PASSWORD}
    )

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"


def _token_for(user_id: int, **overrides: object) -> str:
    settings = get_settings()
    options = {
        "user_id": user_id,
        "token_version": 0,
        "lifetime": timedelta(minutes=5),
        "secret": settings.jwt_secret_key.get_secret_value(),
        "algorithm": settings.jwt_algorithm,
    }
    options.update(overrides)
    return create_access_token(**options).token  # type: ignore[arg-type]


def test_me_without_a_token(client: TestClient) -> None:
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert response.json()["error"]["code"] == "not_authenticated"


def test_me_rejects_bad_tokens(client: TestClient) -> None:
    user_id = me(client, register(client))["id"]
    bad_tokens = [
        "not-a-jwt",
        _token_for(user_id, secret="x" * 40),  # forged signature
        _token_for(user_id, now=datetime.now(UTC) - timedelta(hours=1)),  # expired
        _token_for(user_id, token_version=5),  # revoked version
        _token_for(user_id + 1000),  # no such user
    ]

    for token in bad_tokens:
        response = client.get("/api/v1/auth/me", headers=bearer(token))
        assert response.status_code == 401, token
        assert (
            response.json()["error"]["message"] == "Your session has ended. Please sign in again."
        )


def test_failed_logins_lock_the_email_for_a_while(client: TestClient) -> None:
    register(client)
    register(client, email="ravi@example.com", full_name="Ravi Kumar")
    for _ in range(5):
        assert login(client, "asha@example.com", "wrong password").status_code == 401

    blocked = login(client, "asha@example.com")  # even the right password must wait

    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "rate_limited"
    assert 0 < int(blocked.headers["retry-after"]) <= 15 * 60
    assert login(client, "ravi@example.com").status_code == 200  # other accounts unaffected


def test_a_successful_login_clears_earlier_failures(client: TestClient) -> None:
    register(client)
    for _ in range(4):
        login(client, "asha@example.com", "wrong password")
    assert login(client, "asha@example.com").status_code == 200

    for _ in range(4):
        assert login(client, "asha@example.com", "wrong password").status_code == 401


def test_sign_in_attempts_are_limited_per_address(client: TestClient) -> None:
    for attempt in range(20):
        login(client, f"user{attempt}@example.com", "guess")

    assert login(client, "someone@example.com", "guess").status_code == 429


def test_change_password_signs_out_other_sessions(client: TestClient) -> None:
    old_token = register(client)
    other_device = login(client, "asha@example.com").json()["access_token"]

    response = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": PASSWORD, "new_password": "a brand new phrase"},
        headers=bearer(old_token),
    )

    assert response.status_code == 200
    assert me(client, response.json()["access_token"])["email"] == "asha@example.com"
    for token in (old_token, other_device):
        assert client.get("/api/v1/auth/me", headers=bearer(token)).status_code == 401
    assert login(client, "asha@example.com", "a brand new phrase").status_code == 200
    assert login(client, "asha@example.com", PASSWORD).status_code == 401


def test_change_password_checks_the_current_password(client: TestClient) -> None:
    token = register(client)

    wrong = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "not it", "new_password": "a brand new phrase"},
        headers=bearer(token),
    )
    same = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": PASSWORD, "new_password": PASSWORD},
        headers=bearer(token),
    )

    # 422 rather than 401, so the client does not treat it as an ended session.
    assert wrong.status_code == 422
    assert field_errors(wrong) == {"body.current_password": "Your current password is incorrect."}
    assert same.status_code == 422
    assert client.get("/api/v1/auth/me", headers=bearer(token)).status_code == 200


def test_logout_all_revokes_every_token(client: TestClient) -> None:
    first = register(client)
    second = login(client, "asha@example.com").json()["access_token"]

    response = client.post("/api/v1/auth/logout-all", headers=bearer(first))

    assert response.status_code == 204
    for token in (first, second):
        assert client.get("/api/v1/auth/me", headers=bearer(token)).status_code == 401
    assert login(client, "asha@example.com").status_code == 200
