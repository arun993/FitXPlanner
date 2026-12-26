"""Request and response bodies for /assistant (the AI fitness assistant)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.core.enums import ChatRole
from app.schemas.common import LocalDate
from app.schemas.diet import PlanNutrients

DISCLAIMER = (
    "The assistant gives educational fitness and nutrition guidance, not medical diagnosis "
    "or treatment. Nutrition figures come from FitPlanner's food database; prices are "
    "estimates."
)


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # The server's AI_MAX_MESSAGE_CHARS (2,000 by default) is checked too.
    message: str = Field(min_length=1, max_length=8000)
    today: LocalDate | None = Field(
        default=None, description="Your local date, so the answer can use today's diary"
    )


class ChatMessageResponse(BaseModel):
    id: int
    role: ChatRole
    content: str
    created_at: datetime


class MentionedFood(BaseModel):
    """A food from the database that the reply mentions, with its real values."""

    id: int
    name: str
    serving: str = Field(description='For example "1 cup (158 g)"')
    per_serving: PlanNutrients
    cost_per_serving_inr: float | None = Field(description="An estimate; None without a price")
    fits_you: bool | None = Field(description="Fits your diet type and allergies")


class AssistantLimits(BaseModel):
    hourly_limit: int
    hourly_remaining: int
    daily_limit: int
    daily_remaining: int


class ChatResponse(BaseModel):
    message: ChatMessageResponse
    reply: ChatMessageResponse
    foods: list[MentionedFood] = Field(
        description="Foods from the database named in the reply, with their values"
    )
    used: list[str] = Field(description="What the assistant was told about you")
    limits: AssistantLimits


class AssistantStatus(BaseModel):
    configured: bool = Field(description="False until the server has an AI_API_KEY")
    model: str | None
    limits: AssistantLimits
    max_message_chars: int
    disclaimer: str = DISCLAIMER


class ChatHistory(BaseModel):
    items: list[ChatMessageResponse] = Field(description="Oldest first")
