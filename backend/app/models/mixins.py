"""Reusable column definitions for ORM models."""

from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import DateTime, Enum, func
from sqlalchemy.orm import Mapped, mapped_column


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


def enum_type(enum_cls: type[StrEnum], name: str) -> Enum:
    """VARCHAR(32) + CHECK constraint storing the enum *values* (e.g. "weight_loss").

    `name` becomes part of the CHECK constraint name (ck_<table>_<name>).
    """
    return Enum(
        enum_cls,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=32,
        values_callable=lambda members: [member.value for member in members],
        validate_strings=True,
    )


def enum_column(enum_cls: type[StrEnum], name: str, **kwargs: Any) -> Any:
    """Shorthand for `mapped_column(enum_type(...))`."""
    return mapped_column(enum_type(enum_cls, name), **kwargs)
