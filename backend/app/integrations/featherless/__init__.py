"""Featherless AI integration (OpenAI-compatible LLM)."""

from app.integrations.featherless.llm import get_llm_client, llm_available

__all__ = ["get_llm_client", "llm_available"]
