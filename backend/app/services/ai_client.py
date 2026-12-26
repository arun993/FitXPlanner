"""Client for any OpenAI-compatible chat completions API (OpenAI, Groq, OpenRouter, Ollama...).

The API key comes from the environment and is used only here, on the server; it is never
logged or returned. Every failure becomes an `AIProviderError` with a kind the assistant
turns into a clear message.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Literal

import httpx2 as httpx

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)

ErrorKind = Literal["timeout", "unavailable", "rejected", "busy", "bad_response"]


class AIProviderError(Exception):
    def __init__(self, kind: ErrorKind, detail: str) -> None:
        super().__init__(detail)
        self.kind = kind


@dataclass(frozen=True, slots=True)
class ChatReply:
    content: str
    model: str
    prompt_tokens: int | None
    completion_tokens: int | None


class AIClient:
    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None) -> None:
        self._settings = settings
        self._transport = transport

    @property
    def configured(self) -> bool:
        return self._settings.ai_enabled

    @property
    def model(self) -> str:
        return self._settings.ai_model

    def chat(self, messages: list[dict[str, str]]) -> ChatReply:
        settings = self._settings
        if settings.ai_api_key is None:
            raise AIProviderError("rejected", "no API key")
        payload: dict[str, Any] = {
            "model": settings.ai_model,
            "messages": messages,
            "max_tokens": settings.ai_max_output_tokens,
            "temperature": settings.ai_temperature,
        }
        headers = {"Authorization": f"Bearer {settings.ai_api_key.get_secret_value()}"}
        try:
            with httpx.Client(
                base_url=settings.ai_base_url,
                timeout=settings.ai_timeout_seconds,
                transport=self._transport,
            ) as client:
                response = client.post("/chat/completions", json=payload, headers=headers)
        except httpx.TimeoutException as exc:
            logger.warning("AI provider timed out after %ss", settings.ai_timeout_seconds)
            raise AIProviderError("timeout", "timed out") from exc
        except httpx.HTTPError as exc:
            logger.warning("AI provider unreachable: %s", type(exc).__name__)
            raise AIProviderError("unavailable", type(exc).__name__) from exc

        status = response.status_code
        if status != 200:
            logger.warning("AI provider answered %s for model %s", status, settings.ai_model)
            if status == 429:
                raise AIProviderError("busy", "provider rate limit")
            if status >= 500:
                raise AIProviderError("unavailable", f"status {status}")
            # 400, 401, 403, 404: a wrong key, model name or base URL.
            raise AIProviderError("rejected", f"status {status}")
        return _parse(response, settings.ai_model)


def _parse(response: httpx.Response, default_model: str) -> ChatReply:
    try:
        body = response.json()
        content = body["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise AIProviderError("bad_response", "unexpected response shape") from exc
    if not isinstance(content, str) or not content.strip():
        raise AIProviderError("bad_response", "empty reply")
    usage = body.get("usage") if isinstance(body.get("usage"), dict) else {}

    def tokens(key: str) -> int | None:
        value = usage.get(key)
        return value if isinstance(value, int) and value >= 0 else None

    model = body.get("model") if isinstance(body.get("model"), str) else default_model
    return ChatReply(
        content=content.strip(),
        model=model[:100],
        prompt_tokens=tokens("prompt_tokens"),
        completion_tokens=tokens("completion_tokens"),
    )


def get_ai_client() -> AIClient:
    """FastAPI dependency; tests override it with a client on a fake transport."""
    return AIClient(get_settings())
