"""Shared FastAPI dependencies (typed with Annotated so they can be reused in signatures)."""

from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import AuthenticationError
from app.core.rate_limit import Limiter
from app.core.security import InvalidTokenError, decode_access_token
from app.database.session import get_db
from app.models import User

DbSession = Annotated[Session, Depends(get_db)]
SettingsDep = Annotated[Settings, Depends(get_settings)]

# tokenUrl powers Swagger's "Authorize" button (docs at /api/docs). auto_error=False lets a
# missing token produce the standard error envelope instead of FastAPI's default body.
_bearer = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token", auto_error=False)

SESSION_ENDED = "Your session has ended. Please sign in again."


def get_current_user(
    db: DbSession, settings: SettingsDep, token: Annotated[str | None, Depends(_bearer)]
) -> User:
    if not token:
        raise AuthenticationError("Sign in to continue.")
    try:
        claims = decode_access_token(
            token,
            secret=settings.jwt_secret_key.get_secret_value(),
            algorithm=settings.jwt_algorithm,
        )
    except InvalidTokenError as exc:
        raise AuthenticationError(SESSION_ENDED) from exc

    user = db.get(User, claims.user_id)
    # token_version changes on password change, "sign out everywhere" and guest upgrade.
    if user is None or not user.is_active or user.token_version != claims.token_version:
        raise AuthenticationError(SESSION_ENDED)
    return user


def get_rate_limiter(request: Request) -> Limiter:
    return request.app.state.rate_limiter


CurrentUserDep = Annotated[User, Depends(get_current_user)]
RateLimiterDep = Annotated[Limiter, Depends(get_rate_limiter)]


def client_ip(request: Request) -> str:
    """The caller's address. Behind nginx, Uvicorn's --proxy-headers fills it from
    X-Forwarded-For (see backend/Dockerfile). On Vercel the edge network sets
    X-Vercel-Forwarded-For (and X-Real-IP) to the visitor's address and overwrites any value
    a client sends, so those are trusted there, and only there (D110)."""
    if get_settings().on_vercel:
        for header in ("x-vercel-forwarded-for", "x-real-ip", "x-forwarded-for"):
            value = request.headers.get(header, "").split(",")[0].strip()
            if value:
                return value[:64]
    return request.client.host if request.client else "unknown"
