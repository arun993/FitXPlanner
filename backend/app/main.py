"""FitPlanner API application factory.

Run locally:   uvicorn app.main:app --reload
API docs:      http://localhost:8000/api/docs
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import Settings, get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.core.rate_limit import RateLimiter
from app.database.rate_limits import DatabaseRateLimiter
from app.database.session import get_session_factory
from app.schemas.common import ErrorResponse

logger = logging.getLogger(__name__)

DESCRIPTION = """
**Smart Fitness. Smarter Nutrition. Affordable Living.**

REST API for FitPlanner: body analysis, budget-aware Indian diet plans, calorie
calculator, food diary, workouts, progress tracking, grocery lists and an AI assistant.

All nutrition values are calculated from food composition data stored in the database.
Prices are editable estimates, not live market prices. Guidance is educational and is
not medical advice.
"""


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        logger.info(
            "%s %s starting (environment=%s, ai_assistant=%s)",
            settings.app_name,
            settings.app_version,
            settings.environment,
            "configured" if settings.ai_enabled else "not configured",
        )
        yield

    app = FastAPI(
        title=f"{settings.app_name} API",
        version=settings.app_version,
        description=DESCRIPTION,
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url=f"{settings.api_v1_prefix}/openapi.json",
        lifespan=lifespan,
        responses={
            422: {"model": ErrorResponse, "description": "Validation error"},
            500: {"model": ErrorResponse, "description": "Unexpected server error"},
        },
    )

    # Bearer tokens are sent in the Authorization header, so cookies are never needed.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    # One limiter per application instance, so each test app starts with fresh counts.
    # On Vercel the counts live in the database, shared by every copy of the API (D109).
    app.state.rate_limiter = (
        DatabaseRateLimiter(get_session_factory) if settings.limits_in_database else RateLimiter()
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):  # noqa: ANN001, ANN202
        """API answers carry private data: never cache them, never sniff their type (D111)."""
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        if request.url.path.startswith(settings.api_v1_prefix):
            response.headers.setdefault("Cache-Control", "no-store")
        return response

    register_exception_handlers(app)
    app.include_router(api_router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
