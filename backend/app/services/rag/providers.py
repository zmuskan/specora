"""Optional language model access. Nothing outside this file knows which service is used."""

from __future__ import annotations

import json
from typing import Any, Protocol

import httpx

from app.core.config import Settings


class ProviderError(RuntimeError):
    """The model failed or returned something unusable. Callers use the rule-based path."""


class GenerationProvider(Protocol):
    name: str

    def complete_json(self, system: str, user: str) -> dict[str, Any]: ...


class OpenAICompatibleProvider:
    """Any server with a /chat/completions endpoint. The key stays on the server."""

    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None):
        self.name = settings.generation_model
        headers = {}
        if key := settings.generation_api_key.get_secret_value():
            headers["Authorization"] = f"Bearer {key}"
        self._client = httpx.Client(
            base_url=settings.generation_base_url.rstrip("/") + "/",
            headers=headers,
            timeout=settings.generation_timeout_seconds,
            transport=transport,
        )

    def complete_json(self, system: str, user: str) -> dict[str, Any]:
        try:
            response = self._client.post(
                "chat/completions",
                json={
                    "model": self.name,
                    "temperature": 0,
                    "max_tokens": 700,
                    "response_format": {"type": "json_object"},
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                },
            )
            response.raise_for_status()
            data = json.loads(response.json()["choices"][0]["message"]["content"])
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as error:
            raise ProviderError(type(error).__name__) from error
        if not isinstance(data, dict):
            raise ProviderError("not a JSON object")
        return data


_provider: GenerationProvider | None = None


def get_generation_provider(settings: Settings) -> GenerationProvider | None:
    global _provider
    if settings.generation_provider == "none":
        return None
    if _provider is None:
        _provider = OpenAICompatibleProvider(settings)
    return _provider
