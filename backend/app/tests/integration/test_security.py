from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.core.security import (
    InvalidTokenError,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)

SECRET = "s" * 40


def make_token(**overrides: object) -> str:
    options = {
        "user_id": 7,
        "token_version": 2,
        "lifetime": timedelta(minutes=5),
        "secret": SECRET,
        "algorithm": "HS256",
    }
    options.update(overrides)
    return create_access_token(**options).token  # type: ignore[arg-type]


def test_passwords_are_hashed_with_argon2id() -> None:
    stored = hash_password("correct horse battery")

    assert stored.startswith("$argon2id$")
    assert verify_password("correct horse battery", stored) == (True, None)
    assert verify_password("wrong", stored)[0] is False


def test_unknown_account_still_runs_a_hash_check() -> None:
    assert verify_password("anything", None) == (False, None)


def test_token_round_trip() -> None:
    claims = decode_access_token(make_token(), secret=SECRET, algorithm="HS256")

    assert (claims.user_id, claims.token_version) == (7, 2)


def test_expired_token_is_rejected() -> None:
    token = make_token(now=datetime.now(UTC) - timedelta(hours=1))

    with pytest.raises(InvalidTokenError):
        decode_access_token(token, secret=SECRET, algorithm="HS256")


def test_token_signed_with_another_key_is_rejected() -> None:
    with pytest.raises(InvalidTokenError):
        decode_access_token(make_token(secret="x" * 40), secret=SECRET, algorithm="HS256")


@pytest.mark.parametrize("algorithm", ["none", "HS512"])
def test_only_the_configured_algorithm_is_accepted(algorithm: str) -> None:
    payload = {"sub": "7", "ver": 2, "iat": 1, "exp": 4_102_444_800}
    key = None if algorithm == "none" else SECRET * 2  # 80 bytes: long enough for HS512
    token = jwt.encode(payload, key, algorithm=algorithm)

    with pytest.raises(InvalidTokenError):
        decode_access_token(token, secret=SECRET, algorithm="HS256")


@pytest.mark.parametrize(
    "payload",
    [
        {"sub": "7", "iat": 1, "exp": 4_102_444_800},  # no token version
        {"sub": "7", "ver": "2", "iat": 1, "exp": 4_102_444_800},  # version is not an integer
        {"sub": "seven", "ver": 2, "iat": 1, "exp": 4_102_444_800},  # subject is not an id
    ],
)
def test_malformed_claims_are_rejected(payload: dict) -> None:
    token = jwt.encode(payload, SECRET, algorithm="HS256")

    with pytest.raises(InvalidTokenError):
        decode_access_token(token, secret=SECRET, algorithm="HS256")
