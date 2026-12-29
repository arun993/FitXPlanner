"""Hosting: database URLs from providers, serverless settings, rate limits counted in the
database, the visitor's address on Vercel, the daily clean-up endpoint and API headers."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import func, make_url, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import DatabaseSettings, Settings, get_settings
from app.core.enums import ChatRole
from app.core.rate_limit import Limit
from app.database.rate_limits import DatabaseRateLimiter
from app.database.session import engine_options
from app.models import ChatMessage, RateLimitEvent, User
from app.tests.integration.helpers import bearer, start_guest

STRONG = "s" * 40
CRON = "c" * 32


def settings(**overrides: object) -> Settings:
    return Settings(_env_file=None, **{"jwt_secret_key": STRONG, **overrides})  # type: ignore[arg-type]


# --- Settings ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "url",
    [
        "postgres://u:p@ep-x-pooler.ap-southeast-1.aws.neon.tech/neondb?sslmode=require",
        "postgresql://u:p@ep-x-pooler.ap-southeast-1.aws.neon.tech/neondb?sslmode=require",
        "  postgresql+psycopg://u:p@ep-x-pooler.ap-southeast-1.aws.neon.tech/neondb?sslmode=require",
    ],
)
def test_provider_urls_use_the_psycopg_driver(url: str) -> None:
    expected = (
        "postgresql+psycopg://u:p@ep-x-pooler.ap-southeast-1.aws.neon.tech/neondb?sslmode=require"
    )
    assert settings(database_url=url).database_url == expected
    assert DatabaseSettings(_env_file=None, database_url=url).database_url == expected  # type: ignore[call-arg]


def test_vercel_switches_to_shared_limits_and_no_kept_connections(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("VERCEL", raising=False)
    local = settings()
    assert (local.on_vercel, local.limits_in_database, local.keep_db_connections) == (
        False,
        False,
        True,
    )
    monkeypatch.setenv("VERCEL", "1")
    hosted = settings()
    assert (hosted.on_vercel, hosted.limits_in_database, hosted.keep_db_connections) == (
        True,
        True,
        False,
    )
    # Explicit settings win over the automatic choice.
    forced = settings(rate_limit_storage="memory", database_pool="queue")
    assert (forced.limits_in_database, forced.keep_db_connections) == (False, True)
    assert settings(cron_secret="short").cron_enabled is False
    assert settings(cron_secret=CRON).cron_enabled is True


def test_engine_options_for_neons_pooler_and_serverless() -> None:
    pooler = make_url("postgresql+psycopg://u:p@ep-x-pooler.c-2.aws.neon.tech/db")
    direct = make_url("postgresql+psycopg://u:p@ep-x.c-2.aws.neon.tech/db")
    serverless = engine_options(pooler, keep_connections=False)
    assert serverless["poolclass"] is NullPool
    assert serverless["connect_args"] == {"connect_timeout": 10, "prepare_threshold": None}
    kept = engine_options(direct, keep_connections=True)
    assert "poolclass" not in kept and kept["pool_pre_ping"] is True
    assert kept["connect_args"] == {"connect_timeout": 10}
    assert engine_options(make_url("sqlite://"), True)["connect_args"] == {}


# --- Rate limits in the database -----------------------------------------------------------


class Clock:
    def __init__(self) -> None:
        self.now = datetime(2026, 12, 26, 9, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now


def test_database_limits_are_shared_and_slide(
    session_factory: sessionmaker[Session], db_session: Session
) -> None:
    clock = Clock()
    three = Limit(max_events=3, window_seconds=60)
    first = DatabaseRateLimiter(lambda: session_factory, clock)
    second = DatabaseRateLimiter(lambda: session_factory, clock)  # another copy of the API

    first.hit("guests:1.2.3.4", three)
    clock.now += timedelta(seconds=20)
    second.hit("guests:1.2.3.4", three)
    first.hit("guests:1.2.3.4", three)
    assert second.retry_after("guests:1.2.3.4", three) == 40  # the first event expires at 60 s
    assert first.retry_after("guests:5.6.7.8", three) == 0

    clock.now += timedelta(seconds=40)
    assert second.retry_after("guests:1.2.3.4", three) == 0
    # A lower limit than the events in the window waits for enough of them to expire.
    assert first.retry_after("guests:1.2.3.4", Limit(max_events=1, window_seconds=60)) == 20

    first.hit("guests:1.2.3.4", three)  # also drops the expired event
    keys = db_session.scalars(select(RateLimitEvent.key)).all()
    assert keys.count("guests:1.2.3.4") == 3
    second.reset("guests:1.2.3.4")
    assert first.retry_after("guests:1.2.3.4", three) == 0
    first.hit("x" * 500, three)  # long keys are cut, not refused
    assert db_session.scalar(select(func.max(func.length(RateLimitEvent.key)))) == 200


def test_the_app_counts_in_the_database_on_vercel(
    app: FastAPI,
    client: TestClient,
    session_factory: sessionmaker[Session],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app.state.rate_limiter = DatabaseRateLimiter(lambda: session_factory)
    monkeypatch.setenv("VERCEL", "1")
    get_settings.cache_clear()
    try:
        for _ in range(5):
            response = client.post(
                "/api/v1/auth/guest", headers={"x-vercel-forwarded-for": "203.0.113.7"}
            )
            assert response.status_code == 201
        refused = client.post(
            "/api/v1/auth/guest", headers={"x-vercel-forwarded-for": "203.0.113.7"}
        )
        assert refused.status_code == 429
        assert 3500 <= int(refused.headers["Retry-After"]) <= 3600
        # Another visitor has their own count.
        other = client.post(
            "/api/v1/auth/guest", headers={"x-vercel-forwarded-for": "198.51.100.2"}
        )
        assert other.status_code == 201
        # Failed sign-ins stay counted although those requests end in an error.
        bad = {"email": "nobody@example.com", "password": "wrong password"}
        for _ in range(5):
            assert client.post("/api/v1/auth/login", json=bad).status_code == 401
        assert client.post("/api/v1/auth/login", json=bad).status_code == 429
    finally:
        get_settings.cache_clear()


def test_forwarded_headers_are_ignored_off_vercel(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("VERCEL", raising=False)
    get_settings.cache_clear()
    for index in range(5):
        spoofed = {
            "x-vercel-forwarded-for": f"10.0.0.{index}",
            "x-forwarded-for": f"10.0.1.{index}",
        }
        assert client.post("/api/v1/auth/guest", headers=spoofed).status_code == 201
    # All five came from the same real address, so a new header does not help.
    assert (
        client.post(
            "/api/v1/auth/guest", headers={"x-vercel-forwarded-for": "10.9.9.9"}
        ).status_code
        == 429
    )


# --- Daily clean-up ------------------------------------------------------------------------


def test_cleanup_needs_the_cron_secret(app: FastAPI, client: TestClient) -> None:
    path = "/api/v1/internal/cleanup"
    assert client.get(path).status_code == 404  # no secret configured: no endpoint
    app.dependency_overrides[get_settings] = lambda: get_settings().model_copy(
        update={"cron_secret": SecretStr(CRON)}
    )
    assert client.get(path).status_code == 404
    assert client.get(path, headers={"Authorization": "Bearer wrong"}).status_code == 404
    assert client.get(path, headers={"Authorization": CRON}).status_code == 404
    response = client.get(path, headers={"Authorization": f"Bearer {CRON}"})
    assert response.status_code == 200
    assert response.json() == {
        "guests_deleted": 0,
        "rate_limit_events_deleted": 0,
        "cleared_messages_deleted": 0,
    }
    assert path not in str(client.get("/api/v1/openapi.json").json()["paths"])


def test_cleanup_removes_what_has_expired(
    app: FastAPI, client: TestClient, db_session: Session
) -> None:
    app.dependency_overrides[get_settings] = lambda: get_settings().model_copy(
        update={"cron_secret": SecretStr(CRON)}
    )
    fresh = start_guest(client)
    old_guest = User(
        full_name="Guest", is_guest=True, created_at=datetime.now(UTC) - timedelta(days=31)
    )
    db_session.add(old_guest)
    db_session.flush()
    long_ago = datetime.now(UTC) - timedelta(days=2)
    db_session.add_all(
        [
            RateLimitEvent(key="old", created_at=long_ago),
            RateLimitEvent(key="new", created_at=datetime.now(UTC)),
            ChatMessage(user_id=old_guest.id, role=ChatRole.USER, content="", created_at=long_ago),
        ]
    )
    db_session.commit()

    response = client.get("/api/v1/internal/cleanup", headers={"Authorization": f"Bearer {CRON}"})
    assert response.json() == {
        "guests_deleted": 1,
        "rate_limit_events_deleted": 1,
        "cleared_messages_deleted": 0,  # removed with the old guest's account
    }
    db_session.expire_all()
    assert db_session.scalars(select(RateLimitEvent.key)).all() == ["new"]
    assert client.get("/api/v1/auth/me", headers=bearer(fresh)).status_code == 200


# --- Headers -------------------------------------------------------------------------------


def test_api_answers_are_never_cached(client: TestClient) -> None:
    token = start_guest(client)
    response = client.get("/api/v1/profile", headers=bearer(token))
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    error = client.get("/api/v1/nope")
    assert (error.status_code, error.headers["Cache-Control"]) == (404, "no-store")
    docs = client.get("/api/docs")
    assert docs.status_code == 200 and "Cache-Control" not in docs.headers
