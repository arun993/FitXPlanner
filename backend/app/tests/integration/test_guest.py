"""Guest accounts: private, sample profile, limited lifetime, upgrade to a full account."""

from datetime import datetime, timedelta

import jwt
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.data.sample_profile import SAMPLE_PROFILE
from app.models import User, UserProfile
from app.services import auth_service
from app.tests.integration.helpers import (
    PASSWORD,
    VALID_PROFILE,
    bearer,
    field_errors,
    login,
    me,
    register,
    start_guest,
)

GUEST_DAYS = get_settings().guest_account_days


def test_a_guest_gets_a_private_account_with_the_sample_profile(client: TestClient) -> None:
    response = client.post("/api/v1/auth/guest")

    assert response.status_code == 201
    token = response.json()["access_token"]
    assert response.json()["expires_in"] == GUEST_DAYS * 24 * 3600
    account = me(client, token)
    assert account["is_guest"] is True
    assert account["email"] is None
    assert account["full_name"] == "Guest"
    assert account["has_profile"] is True  # no onboarding needed
    expires = datetime.fromisoformat(account["guest_expires_at"])
    assert (
        timedelta(days=GUEST_DAYS - 1)
        < expires - auth_service.utc_now()
        <= timedelta(days=GUEST_DAYS)
    )

    profile = client.get("/api/v1/profile", headers=bearer(token)).json()
    for field, value in SAMPLE_PROFILE.items():
        assert profile[field] == value, field


def test_the_guest_token_expires_with_the_account(client: TestClient) -> None:
    claims = jwt.decode(start_guest(client), options={"verify_signature": False})

    assert claims["exp"] - claims["iat"] == GUEST_DAYS * 24 * 3600


def test_each_guest_has_separate_data(client: TestClient) -> None:
    first, second = start_guest(client), start_guest(client)
    assert me(client, first)["id"] != me(client, second)["id"]

    client.put("/api/v1/profile", json=VALID_PROFILE, headers=bearer(first))

    assert client.get("/api/v1/profile", headers=bearer(first)).json()["age"] == 24
    assert client.get("/api/v1/profile", headers=bearer(second)).json()["age"] == 21


def test_guest_sign_ups_are_rate_limited(client: TestClient) -> None:
    for _ in range(5):
        start_guest(client)

    response = client.post("/api/v1/auth/guest")

    assert response.status_code == 429
    assert "retry-after" in response.headers


def test_expired_guests_are_deleted_with_their_data(
    client: TestClient, db_session: Session
) -> None:
    settings = get_settings()
    long_ago = auth_service.utc_now() - timedelta(days=GUEST_DAYS + 1)
    expired = auth_service.create_guest(db_session, settings, now=long_ago)
    recent = auth_service.create_guest(
        db_session, settings, now=auth_service.utc_now() - timedelta(days=GUEST_DAYS - 1)
    )
    expired_id, recent_id = expired.id, recent.id
    register(client)

    start_guest(client)  # creating a guest removes expired ones first

    db_session.expire_all()
    remaining = set(db_session.scalars(select(User.id)))
    assert expired_id not in remaining
    assert recent_id in remaining
    assert db_session.get(UserProfile, expired_id) is None
    assert db_session.scalar(select(func.count()).select_from(User)) == 3


def test_cleanup_ignores_registered_accounts(client: TestClient, db_session: Session) -> None:
    register(client)
    db_session.query(User).update({User.created_at: datetime(2020, 1, 1)})
    db_session.commit()

    assert auth_service.delete_expired_guests(db_session, get_settings()) == 0


def test_upgrade_keeps_the_data_and_retires_the_guest_token(client: TestClient) -> None:
    guest_token = start_guest(client)
    edited = {**VALID_PROFILE, "daily_budget_inr": 220.0}
    client.put("/api/v1/profile", json=edited, headers=bearer(guest_token))

    response = client.post(
        "/api/v1/auth/upgrade",
        json={"full_name": "Asha Rao", "email": "Asha@Example.com", "password": PASSWORD},
        headers=bearer(guest_token),
    )

    assert response.status_code == 200
    token = response.json()["access_token"]
    assert response.json()["expires_in"] == get_settings().access_token_expire_minutes * 60
    account = me(client, token)
    assert account["is_guest"] is False
    assert account["email"] == "asha@example.com"
    assert account["guest_expires_at"] is None
    assert client.get("/api/v1/profile", headers=bearer(token)).json()["daily_budget_inr"] == 220
    assert client.get("/api/v1/auth/me", headers=bearer(guest_token)).status_code == 401
    assert login(client, "asha@example.com").status_code == 200


def test_upgrade_needs_a_free_email(client: TestClient) -> None:
    register(client)
    guest_token = start_guest(client)

    response = client.post(
        "/api/v1/auth/upgrade",
        json={"full_name": "Asha", "email": "asha@example.com", "password": PASSWORD},
        headers=bearer(guest_token),
    )

    assert response.status_code == 409
    assert field_errors(response) == {"body.email": "An account with this email already exists."}
    assert me(client, guest_token)["is_guest"] is True


def test_registered_accounts_cannot_be_upgraded(client: TestClient) -> None:
    token = register(client)

    response = client.post(
        "/api/v1/auth/upgrade",
        json={"full_name": "Asha", "email": "new@example.com", "password": PASSWORD},
        headers=bearer(token),
    )

    assert response.status_code == 409


def test_leaving_a_guest_account_deletes_it_and_its_data(
    client: TestClient, db_session: Session
) -> None:
    token = start_guest(client)
    other_guest = start_guest(client)
    guest_id = me(client, token)["id"]

    response = client.delete("/api/v1/auth/guest", headers=bearer(token))

    assert response.status_code == 204
    db_session.expire_all()
    assert db_session.get(User, guest_id) is None
    assert db_session.get(UserProfile, guest_id) is None
    assert client.get("/api/v1/auth/me", headers=bearer(token)).status_code == 401
    assert me(client, other_guest)["is_guest"] is True


def test_registered_accounts_cannot_use_the_guest_delete(client: TestClient) -> None:
    token = register(client)

    assert client.delete("/api/v1/auth/guest", headers=bearer(token)).status_code == 409
    assert me(client, token)["email"] == "asha@example.com"


def test_guests_have_no_password_to_change_or_sessions_to_end(client: TestClient) -> None:
    token = start_guest(client)

    change = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "x", "new_password": "a brand new phrase"},
        headers=bearer(token),
    )
    logout_all = client.post("/api/v1/auth/logout-all", headers=bearer(token))

    assert change.status_code == 409
    assert logout_all.status_code == 409
    assert me(client, token)["is_guest"] is True
