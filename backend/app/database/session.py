"""Engine and session factory.

The engine is created lazily on first use so that importing the application (for example
in tests or Alembic) never opens a database connection by itself.
"""

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine, make_url
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


@lru_cache
def get_engine() -> Engine:
    settings = get_settings()
    url = make_url(settings.database_url)
    connect_args: dict[str, object] = {}
    if url.get_backend_name() == "postgresql":
        # Fail fast (health check, start-up) instead of hanging on an unreachable host.
        connect_args["connect_timeout"] = 5
    return create_engine(
        url,
        echo=settings.database_echo,
        pool_pre_ping=True,  # transparently replace connections dropped by the server
        connect_args=connect_args,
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
