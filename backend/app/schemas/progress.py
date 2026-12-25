"""Request and response bodies for /progress (weight and measurement check-ins)."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator

from app.schemas.common import LocalDate

# Same ranges as the progress_records table's CHECK constraints, and the profile's weight.
_DECIMALS = {
    "weight_kg": 2,
    "waist_cm": 1,
    "chest_cm": 1,
    "arm_cm": 1,
    "hip_cm": 1,
    "body_fat_pct": 1,
}


class ProgressInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    recorded_on: LocalDate
    weight_kg: float = Field(ge=25, le=300)
    waist_cm: float | None = Field(default=None, ge=30, le=250)
    chest_cm: float | None = Field(default=None, ge=30, le=250)
    arm_cm: float | None = Field(default=None, ge=10, le=100)
    hip_cm: float | None = Field(default=None, ge=30, le=250)
    body_fat_pct: float | None = Field(default=None, ge=3, le=70)
    notes: str | None = Field(default=None, max_length=500)

    @field_validator(*_DECIMALS)
    @classmethod
    def _stored_precision(cls, value: float | None, info: ValidationInfo) -> float | None:
        return None if value is None else round(value, _DECIMALS[info.field_name or ""])

    @field_validator("notes")
    @classmethod
    def _blank_is_none(cls, value: str | None) -> str | None:
        stripped = (value or "").strip()
        return stripped or None


class ProgressRecordResponse(BaseModel):
    id: int
    recorded_on: date
    weight_kg: float
    waist_cm: float | None
    chest_cm: float | None
    arm_cm: float | None
    hip_cm: float | None
    body_fat_pct: float | None
    notes: str | None
    created_at: datetime
    updated_at: datetime


class SavedProgressRecord(ProgressRecordResponse):
    profile_updated: bool = Field(
        description="True when this, your newest check-in, changed your profile's weight or "
        "body fat (and so your targets)"
    )


class ProgressHistory(BaseModel):
    items: list[ProgressRecordResponse] = Field(description="Oldest first")
    total: int


class GoalProgressResponse(BaseModel):
    direction: Literal["lose", "gain", "maintain"]
    start_date: date = Field(description="Your first check-in")
    start_weight_kg: float
    current_date: date = Field(description="Your newest check-in")
    current_weight_kg: float
    target_weight_kg: float
    change_kg: float
    remaining_kg: float = Field(description="Target minus current; 0 once reached")
    completion_pct: float | None = Field(description="None when the goal is to keep the weight")
    reached: bool


class PeriodSummaryResponse(BaseModel):
    start: date
    end: date = Field(description="Today for the current period")
    check_ins: int
    average_weight_kg: float | None
    weight_change_kg: float | None = Field(
        description="The period's last check-in minus the last check-in before the period"
    )
    logged_days: int = Field(description="Days with diary entries")
    average_kcal: float | None = Field(description="Per logged day")
    average_protein_g: float | None


class ProgressSummary(BaseModel):
    goal: GoalProgressResponse | None = Field(description="None before the first check-in")
    target_kcal: float | None = Field(description="Your current calorie target, for comparison")
    weeks: list[PeriodSummaryResponse] = Field(description="Newest first; weeks start Monday")
    months: list[PeriodSummaryResponse] = Field(description="Newest first")
