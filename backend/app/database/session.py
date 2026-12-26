"""Engine and session factory.

The engine is created lazily on first use so that importing the application (for example
in tests or Alembic) never opens a database connection by itself.
"""

from collections.abc import Iterator
from functools import lru_cache
from typing import Any

from sqlalchemy import URL, Engine, create_engine, make_url
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import get_settings


def engine_options(url: URL, keep_connections: bool) -> dict[str, Any]:
    """Options for `create_engine`: a small pool in a long-running process; none on
    serverless hosts, where each request may run in a fresh copy of the API."""
    options: dict[str, Any] = {}
    connect_args: dict[str, Any] = {}
    if url.get_backend_name() == "postgresql":
        # Fail fast instead of hanging; Neon wakes a suspended database in about a second.
        connect_args["connect_timeout"] = 10
        if "-pooler." in (url.host or ""):
            # Neon's pooler (PgBouncer, transaction mode) shares server connections between
            # clients, so psycopg must not keep prepared statements on them.
            connect_args["prepare_threshold"] = None
    if keep_connections:
        options["pool_pre_ping"] = True  # replace connections dropped by the server
        options["pool_recycle"] = 300
    else:
        options["poolclass"] = NullPool
    options["connect_args"] = connect_args
    return options


@lru_cache
def get_engine() -> Engine:
    settings = get_settings()
    url = make_url(settings.database_url)
    return create_engine(
        url,
        echo=settings.database_echo,
        **engine_options(url, settings.keep_db_connections),
    )


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """FastAPI dependency: one session per request, always closed afterwards.

    Services commit explicitly; anything not committed is rolled back on close.
    """
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()
