"""food catalog fields

food_items gains `notes` (caveats shown with a food) and `is_common` (everyday foods listed
first). Name uniqueness per owner becomes case-insensitive and ignores deleted custom foods,
which are kept for history.

Revision ID: 107b05e8d1b7
Revises: 0265da95861f
Create Date: 2026-12-25 12:07:15.051876
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "107b05e8d1b7"
down_revision: str | None = "0265da95861f"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("food_items", sa.Column("notes", sa.String(length=300), nullable=True))
    op.add_column(
        "food_items",
        sa.Column("is_common", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.drop_constraint(op.f("uq_food_items_owner_id_name"), "food_items", type_="unique")
    op.create_index(
        "uq_food_items_owner_name_active",
        "food_items",
        ["owner_id", sa.literal_column("lower(name)")],
        unique=True,
        postgresql_where=sa.text("is_active"),
        sqlite_where=sa.text("is_active"),
    )


def downgrade() -> None:
    op.drop_index("uq_food_items_owner_name_active", table_name="food_items")
    # The old constraint counts deleted foods too: rename deleted ones that would collide.
    op.execute(
        "UPDATE food_items SET name = left(name, 130) || ' (deleted ' || id || ')' "
        "WHERE NOT is_active AND EXISTS (SELECT 1 FROM food_items other "
        "WHERE other.id <> food_items.id AND other.owner_id = food_items.owner_id "
        "AND other.name = food_items.name)"
    )
    op.create_unique_constraint(
        op.f("uq_food_items_owner_id_name"), "food_items", ["owner_id", "name"]
    )
    op.drop_column("food_items", "is_common")
    op.drop_column("food_items", "notes")
