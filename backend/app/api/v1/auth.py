"""Registration, sign-in (JSON and Swagger form), guest accounts and session management."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import (
    CurrentUserDep,
    DbSession,
    RateLimiterDep,
    SettingsDep,
    client_ip,
)
from app.core.config import Settings
from app.core.exceptions import AuthenticationError, RateLimitError
from app.core.rate_limit import Limit, RateLimiter
from app.models import User
from app.schemas.auth import (
    ChangePasswordRequest,
    CurrentUserResponse,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UpgradeGuestRequest,
)
from app.schemas.common import ErrorResponse
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])

# Sign-in: every attempt counts per address; failures also count per email, which slows
# password guessing against one account (a success clears that count).
LOGIN_PER_IP = Limit(max_events=20, window_seconds=15 * 60)
LOGIN_FAILURES_PER_EMAIL = Limit(max_events=5, window_seconds=15 * 60)
ACCOUNTS_PER_IP = Limit(max_events=10, window_seconds=60 * 60)
GUESTS_PER_IP = Limit(max_events=5, window_seconds=60 * 60)

_ERRORS = {
    401: {"model": ErrorResponse, "description": "Not signed in, or the session has ended"},
    409: {"model": ErrorResponse, "description": "Conflict, e.g. the email is already registered"},
    429: {"model": ErrorResponse, "description": "Too many attempts; see Retry-After"},
}


def _respond(user: User, settings: Settings) -> TokenResponse:
    token = auth_service.issue_access_token(user, settings)
    return TokenResponse(access_token=token.token, expires_in=token.expires_in_seconds)


def _enforce(limiter: RateLimiter, key: str, limit: Limit, message: str) -> None:
    wait = limiter.retry_after(key, limit)
    if wait:
        raise RateLimitError(message, retry_after_seconds=wait)


def _sign_in(
    db: DbSession, settings: Settings, limiter: RateLimiter, ip: str, email: str, password: str
) -> TokenResponse:
    ip_key = f"login-ip:{ip}"
    email_key = f"login-email:{auth_service.normalize_email(email)}"
    too_many = "Too many sign-in attempts. Please wait a few minutes and try again."
    _enforce(limiter, ip_key, LOGIN_PER_IP, too_many)
    _enforce(limiter, email_key, LOGIN_FAILURES_PER_EMAIL, too_many)
    limiter.hit(ip_key, LOGIN_PER_IP)
    try:
        user = auth_service.authenticate(db, email=email, password=password)
    except AuthenticationError:
        limiter.hit(email_key, LOGIN_FAILURES_PER_EMAIL)
        raise
    limiter.reset(email_key)
    return _respond(user, settings)


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    summary="Create an account",
    responses={409: _ERRORS[409], 429: _ERRORS[429]},
)
def register(
    body: RegisterRequest,
    request: Request,
    db: DbSession,
    settings: SettingsDep,
    limiter: RateLimiterDep,
) -> TokenResponse:
    key = f"accounts:{client_ip(request)}"
    _enforce(limiter, key, ACCOUNTS_PER_IP, "Too many new accounts from this network. Try later.")
    limiter.hit(key, ACCOUNTS_PER_IP)
    user = auth_service.register_user(
        db, full_name=body.full_name, email=body.email, password=body.password
    )
    return _respond(user, settings)


@router.post(
    "/login",
    summary="Sign in with email and password",
    responses={401: _ERRORS[401], 429: _ERRORS[429]},
)
def login(
    body: LoginRequest,
    request: Request,
    db: DbSession,
    settings: SettingsDep,
    limiter: RateLimiterDep,
) -> TokenResponse:
    return _sign_in(db, settings, limiter, client_ip(request), body.email, body.password)


@router.post(
    "/token",
    summary="Sign in with the OAuth2 password form (used by the Swagger Authorize button)",
    responses={401: _ERRORS[401], 429: _ERRORS[429]},
)
def token(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    request: Request,
    db: DbSession,
    settings: SettingsDep,
    limiter: RateLimiterDep,
) -> TokenResponse:
    return _sign_in(db, settings, limiter, client_ip(request), form.username, form.password)


@router.post(
    "/guest",
    status_code=status.HTTP_201_CREATED,
    summary="Start a guest account with an editable sample profile",
    description=(
        "Creates a private account without email or password. The returned token is the only "
        "way into it and expires when the account is deleted (GUEST_ACCOUNT_DAYS after "
        "creation). POST /auth/upgrade keeps the data under a normal account."
    ),
    responses={429: _ERRORS[429]},
)
def create_guest(
    request: Request, db: DbSession, settings: SettingsDep, limiter: RateLimiterDep
) -> TokenResponse:
    key = f"guests:{client_ip(request)}"
    _enforce(
        limiter,
        key,
        GUESTS_PER_IP,
        "Too many guest accounts from this network. Try again later, or create an account.",
    )
    limiter.hit(key, GUESTS_PER_IP)
    return _respond(auth_service.create_guest(db, settings), settings)


@router.delete(
    "/guest",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Leave the current guest account, deleting it and all of its data",
    responses={401: _ERRORS[401], 409: _ERRORS[409]},
)
def delete_guest(user: CurrentUserDep, db: DbSession) -> Response:
    auth_service.delete_guest_account(db, user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", summary="The signed-in account", responses={401: _ERRORS[401]})
def me(user: CurrentUserDep, settings: SettingsDep) -> CurrentUserResponse:
    return CurrentUserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_guest=user.is_guest,
        has_profile=user.profile is not None,
        guest_expires_at=auth_service.guest_expires_at(user, settings) if user.is_guest else None,
    )


@router.post(
    "/upgrade",
    summary="Turn the current guest account into a registered account",
    responses={401: _ERRORS[401], 409: _ERRORS[409], 429: _ERRORS[429]},
)
def upgrade(
    body: UpgradeGuestRequest,
    request: Request,
    user: CurrentUserDep,
    db: DbSession,
    settings: SettingsDep,
    limiter: RateLimiterDep,
) -> TokenResponse:
    key = f"accounts:{client_ip(request)}"
    _enforce(limiter, key, ACCOUNTS_PER_IP, "Too many new accounts from this network. Try later.")
    limiter.hit(key, ACCOUNTS_PER_IP)
    user = auth_service.upgrade_guest(
        db, user, full_name=body.full_name, email=body.email, password=body.password
    )
    return _respond(user, settings)


@router.post(
    "/change-password",
    summary="Change the password and sign out every other session",
    description="Returns a new token for this session; tokens issued before stop working.",
    responses={401: _ERRORS[401], 409: _ERRORS[409]},
)
def change_password(
    body: ChangePasswordRequest, user: CurrentUserDep, db: DbSession, settings: SettingsDep
) -> TokenResponse:
    user = auth_service.change_password(
        db, user, current_password=body.current_password, new_password=body.new_password
    )
    return _respond(user, settings)


@router.post(
    "/logout-all",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Sign out on every device, including this one",
    responses={401: _ERRORS[401], 409: _ERRORS[409]},
)
def logout_all(user: CurrentUserDep, db: DbSession) -> Response:
    auth_service.sign_out_everywhere(db, user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
