"""Featherless AI client (OpenAI-compatible chat + embeddings).

Featherless exposes an OpenAI-compatible REST API. When no API key is
configured every method degrades gracefully (``available()`` is False and
callers fall back to the offline demo responder) so the whole application
still runs for the demo.
"""

from __future__ import annotations

import logging

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

_TIMEOUT = httpx.Timeout(60.0, connect=10.0)


class LLMClient:
    """Thin OpenAI-compatible wrapper around the Featherless endpoint."""

    def __init__(self) -> None:
        self._client = httpx.Client(
            base_url=settings.featherless_base_url,
            timeout=_TIMEOUT,
            headers={
                "Authorization": f"Bearer {settings.featherless_api_key}",
                "Content-Type": "application/json",
            },
        )

    def available(self) -> bool:
        return settings.llm_enabled

    def chat(
        self,
        messages: list[dict],
        *,
        temperature: float = 0.4,
        max_tokens: int = 900,
        json_mode: bool = False,
    ) -> str | None:
        """Call chat/completions. Returns the message text or None on failure."""
        if not self.available():
            return None
        payload: dict = {
            "model": settings.featherless_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        try:
            resp = self._client.post("/chat/completions", json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]
        except Exception as exc:  # noqa: BLE001 - degrade, never crash
            logger.warning("LLM chat failed: %s", exc)
            return None

    def embed(self, texts: list[str]) -> list[list[float]] | None:
        """Embed a batch of texts. Returns None when unavailable."""
        if not settings.featherless_embedding_model:
            return None
        try:
            resp = self._client.post(
                "/embeddings",
                json={"model": settings.featherless_embedding_model, "input": texts},
            )
            resp.raise_for_status()
            data = resp.json()
            return [item["embedding"] for item in data["data"]]
        except Exception as exc:  # noqa: BLE001
            logger.warning("LLM embed failed: %s", exc)
            return None

    def close(self) -> None:
        self._client.close()


# Lazily-instantiated singleton.
_instance: LLMClient | None = None


def get_llm_client() -> LLMClient:
    global _instance
    if _instance is None:
        _instance = LLMClient()
    return _instance


def llm_available() -> bool:
    return settings.llm_enabled and get_llm_client().available()
