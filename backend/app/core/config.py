"""Application settings loaded from environment variables (and an optional .env file).

Every secret (JWT key, database password, AI API key) comes from the environment.
Nothing secret has a default value, so a misconfigured deployment fails at start-up
instead of running with a guessable key.
"""

import os
from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_SECRET_HINT = 'python -c "import secrets; print(secrets.token_urlsafe(48))"'


class DatabaseSettings(BaseSettings):
    """The subset needed by Alembic and scripts, which must not require app secrets."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "postgresql+psycopg://fitplanner:fitplanner@localhost:5432/fitplanner"
    database_echo: bool = False

    @field_validator("database_url")
    @classmethod
    def _use_psycopg_driver(cls, value: str) -> str:
        """Accept the URLs hosting providers hand out ("postgres://..." or "postgresql://...",
        as Neon's console shows them) and use the psycopg 3 driver for them."""
        value = value.strip()
        for prefix in ("postgres://", "postgresql://"):
            if value.startswith(prefix):
                return "postgresql+psycopg://" + value[len(prefix) :]
        return value


class Settings(DatabaseSettings):
    # --- Application -------------------------------------------------------------
    app_name: str = "FitPlanner"
    app_version: str = "0.1.0"
    environment: Literal["development", "test", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    api_v1_prefix: str = "/api/v1"

    # --- Security ----------------------------------------------------------------
    jwt_secret_key: SecretStr
    jwt_algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"
    access_token_expire_minutes: int = Field(default=480, ge=5, le=10080)

    # A guest has no password, so its access token is the only key to the account and lives
    # as long as the account does. Guest accounts are deleted this many days after creation.
    guest_account_days: int = Field(default=30, ge=1, le=90)

    # Comma-separated list, e.g. "http://localhost:5173,https://fitplanner.example.com"
    cors_origins: str = "http://localhost:5173"

    # --- AI assistant (any OpenAI-compatible chat completions API) ----------------
    ai_api_key: SecretStr | None = None
    ai_base_url: str = "https://api.openai.com/v1"
    ai_model: str = "gpt-4o-mini"
    ai_timeout_seconds: float = Field(default=30.0, gt=0, le=120)
    ai_max_output_tokens: int = Field(default=700, ge=64, le=4096)
    ai_temperature: float = Field(default=0.4, ge=0, le=2)
    ai_hourly_request_limit: int = Field(default=20, ge=1)
    ai_daily_request_limit: int = Field(default=100, ge=1)
    # Guest accounts cost nothing to create, so they get fewer questions.
    ai_guest_hourly_request_limit: int = Field(default=5, ge=1)
    ai_guest_daily_request_limit: int = Field(default=20, ge=1)
    ai_max_message_chars: int = Field(default=2000, ge=100, le=8000)

    # --- Hosting -----------------------------------------------------------------
    # "auto": Vercel (which sets VERCEL=1) runs many short-lived copies of the API, so rate
    # limits are counted in the database there and connections are not kept between
    # requests. Elsewhere (Docker, local) one long-running process counts in memory.
    rate_limit_storage: Literal["auto", "memory", "database"] = "auto"
    database_pool: Literal["auto", "queue", "null"] = "auto"
    # Vercel Cron sends "Authorization: Bearer <CRON_SECRET>" to the clean-up endpoint.
    cron_secret: SecretStr | None = None

    @model_validator(mode="after")
    def _require_strong_secret(self) -> "Settings":
        # RFC 7518 §3.2: an HMAC key must be at least as long as the hash output.
        minimum = {"HS256": 32, "HS384": 48, "HS512": 64}[self.jwt_algorithm]
        if len(self.jwt_secret_key.get_secret_value().encode()) < minimum:
            raise ValueError(
                f"JWT_SECRET_KEY must be at least {minimum} characters for {self.jwt_algorithm}. "
                f"Generate one with: {_SECRET_HINT}"
            )
        return self

    @field_validator("ai_base_url")
    @classmethod
    def _strip_trailing_slash(cls, value: str) -> str:
        return value.rstrip("/")

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def ai_enabled(self) -> bool:
        return self.ai_api_key is not None and bool(self.ai_api_key.get_secret_value().strip())

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def on_vercel(self) -> bool:
        return bool(os.environ.get("VERCEL"))

    @property
    def limits_in_database(self) -> bool:
        if self.rate_limit_storage == "auto":
            return self.on_vercel
        return self.rate_limit_storage == "database"

    @property
    def keep_db_connections(self) -> bool:
        if self.database_pool == "auto":
            return not self.on_vercel
        return self.database_pool == "queue"

    @property
    def cron_enabled(self) -> bool:
        return self.cron_secret is not None and len(self.cron_secret.get_secret_value()) >= 16


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings instance (cached; tests can clear the cache)."""
    return Settings()  # type: ignore[call-arg]  # values come from the environment
