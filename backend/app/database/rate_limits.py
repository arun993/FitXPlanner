"""Rate limits counted in PostgreSQL, so every copy of the API sees the same counts (D109).

Each call uses its own short session and commits at once: a counted sign-in failure must
stay counted even when the request itself ends in an error and rolls back.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.rate_limit import Limit
from app.models import RateLimitEvent

MAX_KEY_LENGTH = 200
KEEP = timedelta(days=1)  # longer than any window in use


def _now() -> datetime:
    return datetime.now(UTC)


def _aware(moment: datetime) -> datetime:
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


class DatabaseRateLimiter:
    def __init__(
        self,
        session_factory: Callable[[], sessionmaker[Session]],
        clock: Callable[[], datetime] = _now,
    ) -> None:
        # A callable, so the engine is only created when a limit is first checked.
        self._session_factory = session_factory
        self._clock = clock

    def _session(self) -> Session:
        return self._session_factory()()

    @staticmethod
    def _key(key: str) -> str:
        return key[:MAX_KEY_LENGTH]

    def retry_after(self, key: str, limit: Limit) -> int:
        now = self._clock()
        since = now - timedelta(seconds=limit.window_seconds)
        with self._session() as db:
            count, oldest = db.execute(
                select(func.count(), func.min(RateLimitEvent.created_at)).where(
                    RateLimitEvent.key == self._key(key), RateLimitEvent.created_at > since
                )
            ).one()
            if count < limit.max_events:
                return 0
            if count > limit.max_events:
                # The window holds more events than the limit (it was lowered): the wait is
                # until enough of them expire.
                times = db.scalars(
                    select(RateLimitEvent.created_at)
                    .where(RateLimitEvent.key == self._key(key), RateLimitEvent.created_at > since)
                    .order_by(RateLimitEvent.created_at)
                    .offset(count - limit.max_events)
                    .limit(1)
                ).all()
                oldest = times[0]
        expires = _aware(oldest) + timedelta(seconds=limit.window_seconds)
        return max(1, math.ceil((expires - now).total_seconds()))

    def hit(self, key: str, limit: Limit) -> None:
        now = self._clock()
        with self._session() as db:
            db.execute(
                delete(RateLimitEvent).where(
                    RateLimitEvent.key == self._key(key),
                    RateLimitEvent.created_at <= now - timedelta(seconds=limit.window_seconds),
                )
            )
            db.add(RateLimitEvent(key=self._key(key), created_at=now))
            db.commit()

    def reset(self, key: str) -> None:
        with self._session() as db:
            db.execute(delete(RateLimitEvent).where(RateLimitEvent.key == self._key(key)))
            db.commit()


def delete_old_events(db: Session, now: datetime | None = None) -> int:
    """Remove events older than any window. Returns how many were removed."""
    cutoff = (now or _now()) - KEEP
    removed = db.scalars(
        delete(RateLimitEvent)
        .where(RateLimitEvent.created_at < cutoff)
        .returning(RateLimitEvent.id)
    ).all()
    return len(removed)
