"""Body weight and measurement history."""

from datetime import date

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.models.mixins import TimestampMixin


class ProgressRecord(TimestampMixin, Base):
    """One check-in per user per day; weight is required, measurements are optional."""

    __tablename__ = "progress_records"
    __table_args__ = (
        UniqueConstraint("user_id", "recorded_on"),
        CheckConstraint("weight_kg BETWEEN 25 AND 300", name="weight_range"),
        CheckConstraint("waist_cm IS NULL OR waist_cm BETWEEN 30 AND 250", name="waist_range"),
        CheckConstraint("chest_cm IS NULL OR chest_cm BETWEEN 30 AND 250", name="chest_range"),
        CheckConstraint("arm_cm IS NULL OR arm_cm BETWEEN 10 AND 100", name="arm_range"),
        CheckConstraint("hip_cm IS NULL OR hip_cm BETWEEN 30 AND 250", name="hip_range"),
        CheckConstraint(
            "body_fat_pct IS NULL OR body_fat_pct BETWEEN 3 AND 70", name="body_fat_range"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    recorded_on: Mapped[date]
    weight_kg: Mapped[float] = mapped_column(Numeric(5, 2, asdecimal=False))
    waist_cm: Mapped[float | None] = mapped_column(Numeric(5, 1, asdecimal=False))
    chest_cm: Mapped[float | None] = mapped_column(Numeric(5, 1, asdecimal=False))
    arm_cm: Mapped[float | None] = mapped_column(Numeric(5, 1, asdecimal=False))
    hip_cm: Mapped[float | None] = mapped_column(Numeric(5, 1, asdecimal=False))
    body_fat_pct: Mapped[float | None] = mapped_column(Numeric(4, 1, asdecimal=False))
    notes: Mapped[str | None] = mapped_column(String(500))
