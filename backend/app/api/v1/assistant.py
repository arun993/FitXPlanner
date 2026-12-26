"""The AI fitness assistant: educational guidance grounded in your data and the food database.

The provider's API key stays on the server. Questions are limited per hour and per day
(fewer for guest accounts). Every query is scoped to the signed-in user.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status

from app.api.deps import CurrentUserDep, DbSession, RateLimiterDep, SettingsDep
from app.schemas.assistant import AssistantStatus, ChatHistory, ChatRequest, ChatResponse
from app.schemas.common import ErrorResponse
from app.services import assistant_service
from app.services.ai_client import AIClient, get_ai_client

router = APIRouter(prefix="/assistant", tags=["assistant"])

AIClientDep = Annotated[AIClient, Depends(get_ai_client)]

_CHAT_DESCRIPTION = (
    "Answers a fitness or nutrition question. The model is given your profile, targets, "
    "today's food diary, your plans and check-ins, and foods from FitPlanner's database with "
    "their published values and estimated prices, and is told to use only those numbers. "
    "The reply lists the database foods it mentions with their values. Educational "
    "guidance, not medical advice."
)


@router.get("/status", summary="Whether the assistant is set up, and your remaining questions")
def read_status(
    user: CurrentUserDep, db: DbSession, settings: SettingsDep, client: AIClientDep
) -> AssistantStatus:
    return assistant_service.status(db, user, settings, client)


@router.post(
    "/chat",
    summary="Ask the assistant a question",
    description=_CHAT_DESCRIPTION,
    responses={
        422: {"model": ErrorResponse, "description": "Empty or too long"},
        429: {"model": ErrorResponse, "description": "Too many questions; see Retry-After"},
        503: {
            "model": ErrorResponse,
            "description": "Not set up (assistant_not_configured), or the AI service failed "
            "(assistant_unavailable)",
        },
    },
)
def chat(
    body: ChatRequest,
    user: CurrentUserDep,
    db: DbSession,
    settings: SettingsDep,
    client: AIClientDep,
    limiter: RateLimiterDep,
) -> ChatResponse:
    return assistant_service.chat(db, user, settings, client, limiter, body)


@router.get("/history", summary="Your conversation, oldest first")
def read_history(
    user: CurrentUserDep,
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> ChatHistory:
    return ChatHistory(items=assistant_service.history(db, user, limit))


@router.delete(
    "/history",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete your conversation",
    description="The text of every message is removed at once. Today's questions still "
    "count against your limits.",
)
def clear_history(user: CurrentUserDep, db: DbSession) -> Response:
    assistant_service.clear_history(db, user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
