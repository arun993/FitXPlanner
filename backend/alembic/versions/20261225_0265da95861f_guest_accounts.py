"""guest accounts

Guests have no email or password until they upgrade, so both columns become nullable and a
CHECK constraint keeps the two kinds of account consistent. Autogenerate does not detect
CHECK constraints; that part was added by hand.

Revision ID: 0265da95861f
Revises: a3631e26de75
Create Date: 2026-12-25 09:37:43.622176
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0265da95861f"
down_revision: str | None = "a3631e26de75"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

GUEST_CREDENTIALS = (
    "(is_guest AND email IS NULL AND password_hash IS NULL) "
    "OR (NOT is_guest AND email IS NOT NULL AND password_hash IS NOT NULL)"
)


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("is_guest", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.alter_column("users", "email", existing_type=sa.VARCHAR(length=255), nullable=True)
    op.alter_column("users", "password_hash", existing_type=sa.VARCHAR(length=255), nullable=True)
    op.create_check_constraint(op.f("ck_users_guest_credentials"), "users", GUEST_CREDENTIALS)


def downgrade() -> None:
    op.drop_constraint(op.f("ck_users_guest_credentials"), "users", type_="check")
    # Guest rows have no email or password and cannot exist under the old schema.
    # Deleting them cascades to all of their data.
    op.execute("DELETE FROM users WHERE is_guest")
    op.alter_column("users", "password_hash", existing_type=sa.VARCHAR(length=255), nullable=False)
    op.alter_column("users", "email", existing_type=sa.VARCHAR(length=255), nullable=False)
    op.drop_column("users", "is_guest")
