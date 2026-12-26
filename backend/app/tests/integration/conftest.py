"""Shared test fixtures.

API and schema tests run against an in-memory SQLite database built from the ORM metadata,
so they need no database server. To run the same tests against PostgreSQL, point
TEST_DATABASE_URL at a disposable database whose name ends in "_test" (every table in it
is dropped and recreated for each test):

    TEST_DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/fitplanner_test pytest
"""

import os

# Settings are read when app.main is imported, so safe test values must be set first.
os.environ["ENVIRONMENT"] = "test"
os.environ["CORS_ORIGINS"] = "http://localhost:5173"  # CORS tests rely on this exact origin
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret-key-0123456789-abcdefghijklmnop")
os.environ["AI_API_KEY"] = ""  # tests never call a real AI provider

from collections.abc import Iterator  # noqa: E402

import pytest  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import Engine, create_engine, event, make_url  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app import models  # noqa: E402, F401  (registers all tables on Base.metadata)
from app.database.base import Base  # noqa: E402
from app.database.session import get_db  # noqa: E402
from app.main import create_app  # noqa: E402

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "").strip()


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    # Mapper misconfigurations surface as SAWarning; fail the integration tests on them.
    for item in items:
        if "/integration/" in str(item.path):
            item.add_marker(pytest.mark.filterwarnings("error::sqlalchemy.exc.SAWarning"))


def _sqlite_engine() -> Engine:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,  # one shared connection, so every session sees the same DB
    )

    @event.listens_for(engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _record):  # type: ignore[no-untyped-def]
        dbapi_connection.execute("PRAGMA foreign_keys = ON")

    return engine


def _external_engine(url: str) -> Engine:
    database = make_url(url).database or ""
    if not database.endswith("_test"):
        raise pytest.UsageError(
            f"TEST_DATABASE_URL must name a disposable database ending in '_test' "
            f"(got {database!r}): the test fixtures drop every table in it."
        )
    return create_engine(url)


@pytest.fixture
def engine() -> Iterator[Engine]:
    engine = _external_engine(TEST_DATABASE_URL) if TEST_DATABASE_URL else _sqlite_engine()
    Base.metadata.drop_all(engine)  # no-op on a fresh in-memory database
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@pytest.fixture
def db_session(session_factory: sessionmaker[Session]) -> Iterator[Session]:
    session = session_factory()
    yield session
    session.close()


@pytest.fixture
def app(session_factory: sessionmaker[Session]) -> FastAPI:
    application = create_app()

    def _get_test_db() -> Iterator[Session]:
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    application.dependency_overrides[get_db] = _get_test_db
    return application


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client
