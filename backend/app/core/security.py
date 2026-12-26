"""Password hashing (Argon2id through pwdlib) and JWT access tokens (PyJWT).

Access tokens carry the user id (`sub`), issue and expiry times, and the user's
`token_version` (`ver`). Raising users.token_version invalidates every token issued before.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

_hasher = PasswordHash.recommended()

# Checked when the email is unknown, so a failed sign-in takes about as long whether or not
# the account exists. Without it, response times would reveal which emails are registered.
_TIMING_DUMMY_HASH = _hasher.hash("fitplanner-timing-dummy-password")


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, stored_hash: str | None) -> tuple[bool, str | None]:
    """Return (matches, replacement_hash). The replacement is set when the stored hash uses
    outdated parameters and should be saved again."""
    if stored_hash is None:
        _hasher.verify(password, _TIMING_DUMMY_HASH)
        return False, None
    return _hasher.verify_and_update(password, stored_hash)


@dataclass(frozen=True)
class AccessToken:
    token: str
    expires_in_seconds: int


@dataclass(frozen=True)
class TokenClaims:
    user_id: int
    token_version: int


class InvalidTokenError(Exception):
    """The token is malformed, tampered with, expired or missing a claim."""


def create_access_token(
    *,
    user_id: int,
    token_version: int,
    lifetime: timedelta,
    secret: str,
    algorithm: str,
    now: datetime | None = None,
) -> AccessToken:
    issued_at = now or datetime.now(UTC)
    payload = {
        "sub": str(user_id),  # RFC 7519: the subject is a string
        "ver": token_version,
        "iat": int(issued_at.timestamp()),
        "exp": int((issued_at + lifetime).timestamp()),
    }
    return AccessToken(
        token=jwt.encode(payload, secret, algorithm=algorithm),
        expires_in_seconds=int(lifetime.total_seconds()),
    )


def decode_access_token(token: str, *, secret: str, algorithm: str) -> TokenClaims:
    try:
        # Only the configured algorithm is accepted, which rules out "none" and key confusion.
        payload = jwt.decode(
            token,
            secret,
            algorithms=[algorithm],
            options={"require": ["sub", "iat", "exp", "ver"]},
        )
        version = payload["ver"]
        if not isinstance(version, int) or isinstance(version, bool):
            raise InvalidTokenError("Invalid token version")
        return TokenClaims(user_id=int(payload["sub"]), token_version=version)
    except (jwt.PyJWTError, ValueError) as exc:
        raise InvalidTokenError(str(exc)) from exc
