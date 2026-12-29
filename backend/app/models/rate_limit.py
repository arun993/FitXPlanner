"""Rate-limit events, shared by every copy of the API on serverless hosts (D109)."""

from datetime import datetime

from sqlalchemy import DateTime, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class RateLimitEvent(Base):
    """One counted action (a sign-in attempt, a new guest, a plan generated) for a key such
    as "guests:203.0.113.7". Rows older than a day are deleted by the daily clean-up."""

    __tablename__ = "rate_limit_events"
    __table_args__ = (Index("ix_rate_limit_events_key_created", "key", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
