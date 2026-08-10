"""Embedding abstraction for RAG.

Backends, in priority order:
1. Featherless embeddings API (when FEATHERLESS_EMBEDDING_MODEL is set)
2. sentence-transformers (when the optional dependency is installed)
3. Deterministic keyword "hashed embeddings" — clearly labeled demo mode,
   so retrieval works offline without any ML dependency.
"""

from __future__ import annotations

import hashlib
import logging
import math
import re
from typing import Callable

from app.core.config import settings

logger = logging.getLogger(__name__)

_WORD_RE = re.compile(r"[a-z0-9]+")


class _STBackend:
    """Lazy sentence-transformers backend (optional dependency)."""

    _model = None

    def available(self) -> bool:
        try:
            import sentence_transformers  # noqa: F401

            return True
        except Exception:
            return False

    def _load(self):
        if _STBackend._model is None:
            from sentence_transformers import SentenceTransformer

            _STBackend._model = SentenceTransformer("all-MiniLM-L6-v2")
        return _STBackend._model

    def embed(self, texts: list[str]) -> list[list[float]]:
        model = self._load()
        return [v.tolist() for v in model.encode(texts, normalize_embeddings=True)]


_st_backend = _STBackend()


def _hash_embed(texts: list[str], dim: int = 256) -> list[list[float]]:
    """Deterministic hashing embedding for offline demo retrieval.

    Each text is embedded from a bag of (weighted) keyword hashes. This is
    clearly NOT a semantic embedding, but it gives reliable keyword retrieval
    with zero dependencies.
    """
    from collections import Counter

    vectors = []
    for text in texts:
        vec = [0.0] * dim
        tokens = _WORD_RE.findall(text.lower())
        for tok, count in Counter(tokens).items():
            if tok in _STOPWORDS:
                continue
            digest = hashlib.sha256(tok.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:4], "big") % dim
            vec[idx] += math.sqrt(count) * (1 + 0.5 * (digest[4] / 255))
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        vectors.append([v / norm for v in vec])
    return vectors


_STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "for", "on", "with",
    "is", "are", "was", "were", "be", "been", "as", "at", "by", "from",
    "that", "this", "these", "those", "it", "its", "you", "your", "we",
    "what", "which", "who", "how", "when", "where", "can", "will", "do",
    "does", "did", "has", "have", "had", "not", "no", "so", "if", "then",
    "than", "but", "about", "into", "over", "after", "before", "should",
    "would", "could", "all", "any", "each", "may", "might", "must", "please",
}

_EMBED_FN: Callable[[list[str]], list[list[float]]] | None = None


def _init_embed_fn() -> None:
    """Pick the best available embedding backend once."""
    global _EMBED_FN
    if _EMBED_FN is not None:
        return
    if settings.featherless_embedding_model:
        from app.integrations.featherless.llm import get_llm_client

        def _featherless(texts: list[str]) -> list[list[float]]:
            result = get_llm_client().embed(texts)
            if result is None:
                raise RuntimeError("featherless embeddings unavailable")
            return result

        _EMBED_FN = _featherless
        logger.info("RAG embeddings: Featherless (%s)", settings.featherless_embedding_model)
    elif _st_backend.available():
        _EMBED_FN = _st_backend.embed
        logger.info("RAG embeddings: sentence-transformers (all-MiniLM-L6-v2)")
    else:
        _EMBED_FN = _hash_embed
        logger.info("RAG embeddings: offline keyword hashing (demo mode)")


def embed(texts: list[str]) -> list[list[float]]:
    """Embed a list of texts using the best available backend."""
    _init_embed_fn()
    try:
        return _EMBED_FN(texts)
    except Exception as exc:  # noqa: BLE001 - fall back to demo embedding
        logger.warning("Embedding backend failed (%s), falling back to hashing", exc)
        return _hash_embed(texts)


def is_demo_embedding() -> bool:
    """True when no real embedding model is configured."""
    return not (settings.featherless_embedding_model or _st_backend.available())
