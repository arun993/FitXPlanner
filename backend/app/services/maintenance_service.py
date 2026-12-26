"""Daily clean-up: expired guest accounts, old rate-limit events and deleted conversations.

Run by Vercel Cron through GET /api/v1/internal/cleanup, or by
`python -m app.database.cleanup_guests` from cron elsewhere.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.database.rate_limits import delete_old_events
from app.models import ChatMessage
from app.services.auth_service import delete_expired_guests


@dataclass(frozen=True)
class CleanupReport:
    guests_deleted: int
    rate_limit_events_deleted: int
    cleared_messages_deleted: int

    def as_dict(self) -> dict[str, int]:
        return asdict(self)


def run_cleanup(db: Session, settings: Settings, now: datetime | None = None) -> CleanupReport:
    now = now or datetime.now(UTC)
    guests = delete_expired_guests(db, settings, now)
    events = delete_old_events(db, now)
    # Emptied when a user deleted the conversation; kept a day so they still counted (D103).
    cleared = db.scalars(
        delete(ChatMessage)
        .where(ChatMessage.content == "", ChatMessage.created_at <= now - timedelta(days=1))
        .returning(ChatMessage.id)
    ).all()
    db.commit()
    return CleanupReport(guests, events, len(cleared))
