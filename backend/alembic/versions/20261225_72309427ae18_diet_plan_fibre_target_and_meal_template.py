"""Diet plans: the fibre target snapshot and each meal's template.

Revision ID: 72309427ae18
Revises: 107b05e8d1b7
Create Date: 2026-12-25 13:14:33.547839

Both changes only add columns. Existing plans get a fibre target of 0 (no warning about
fibre) and no template key.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "72309427ae18"
down_revision: str | None = "107b05e8d1b7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("diet_meals", sa.Column("template_key", sa.String(length=60), nullable=True))
    op.add_column(
        "diet_plans",
        sa.Column(
            "target_fibre_g",
            sa.Numeric(precision=5, scale=1, asdecimal=False),
            server_default=sa.text("0"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("diet_plans", "target_fibre_g")
    op.drop_column("diet_meals", "template_key")
