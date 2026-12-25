import pytest
from pydantic import ValidationError

from app.core.config import Settings

STRONG_SECRET = "s" * 40


def make_settings(**overrides: object) -> Settings:
    # _env_file=None isolates the test from any developer .env file.
    return Settings(_env_file=None, **{"jwt_secret_key": STRONG_SECRET, **overrides})  # type: ignore[arg-type]


def test_short_jwt_secret_is_rejected() -> None:
    with pytest.raises(ValidationError, match="at least 32 characters"):
        make_settings(jwt_secret_key="too-short")


def test_cors_origins_are_split_and_trimmed() -> None:
    settings = make_settings(cors_origins=" http://localhost:5173, https://app.example.com ,")

    assert settings.cors_origin_list == ["http://localhost:5173", "https://app.example.com"]


@pytest.mark.parametrize("key", [None, "", "   "])
def test_ai_disabled_without_api_key(key: str | None) -> None:
    assert make_settings(ai_api_key=key).ai_enabled is False


def test_ai_enabled_with_api_key_and_base_url_normalised() -> None:
    settings = make_settings(ai_api_key="sk-test", ai_base_url="http://localhost:11434/v1/")

    assert settings.ai_enabled is True
    assert settings.ai_base_url == "http://localhost:11434/v1"


def test_secrets_are_masked_in_repr() -> None:
    settings = make_settings(ai_api_key="sk-very-secret")

    assert "sk-very-secret" not in repr(settings)
    assert STRONG_SECRET not in repr(settings)
