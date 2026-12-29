"""Rate-limit events, so every copy of the API shares the counts (Vercel).

Revision ID: 236f354cef60
Revises: 3a0f584fd9c0
Create Date: 2026-12-26 14:56:52.426063

Only used when limits are counted in the database (RATE_LIMIT_STORAGE, D109).
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "236f354cef60"
down_revision: str | None = "3a0f584fd9c0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "rate_limit_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("key", sa.String(length=200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_rate_limit_events")),
    )
    op.create_index(
        op.f("ix_rate_limit_events_created_at"), "rate_limit_events", ["created_at"], unique=False
    )
    op.create_index(
        "ix_rate_limit_events_key_created", "rate_limit_events", ["key", "created_at"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_rate_limit_events_key_created", table_name="rate_limit_events")
    op.drop_index(op.f("ix_rate_limit_events_created_at"), table_name="rate_limit_events")
    op.drop_table("rate_limit_events")
