"""Workouts: everything an exercise needs, two exercise flags, and a plan's notes.

Revision ID: 3a0f584fd9c0
Revises: 72309427ae18
Create Date: 2026-12-26 02:22:59.566245

`exercise_equipment` lists every piece of equipment an exercise needs (a dumbbell bench
press needs dumbbells and a bench); `exercises.equipment` stays the main piece.
`is_unilateral` marks reps counted for each side, `is_regression` an easier version of
another exercise. Existing plans get no notes.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "3a0f584fd9c0"
down_revision: str | None = "72309427ae18"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

EQUIPMENT = (
    "bodyweight",
    "dumbbell",
    "barbell",
    "bench",
    "machine",
    "cable",
    "resistance_band",
    "kettlebell",
    "pull_up_bar",
)


def upgrade() -> None:
    op.create_table(
        "exercise_equipment",
        sa.Column("exercise_id", sa.Integer(), nullable=False),
        sa.Column(
            "equipment",
            sa.Enum(
                *EQUIPMENT,
                name="equipment",
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["exercise_id"],
            ["exercises.id"],
            name=op.f("fk_exercise_equipment_exercise_id_exercises"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("exercise_id", "equipment", name=op.f("pk_exercise_equipment")),
    )
    for column in ("is_unilateral", "is_regression"):
        op.add_column(
            "exercises",
            sa.Column(column, sa.Boolean(), server_default=sa.false(), nullable=False),
        )
    op.add_column(
        "workout_plans",
        sa.Column(
            "notes",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"),
            server_default="[]",
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("workout_plans", "notes")
    op.drop_column("exercises", "is_regression")
    op.drop_column("exercises", "is_unilateral")
    op.drop_table("exercise_equipment")
