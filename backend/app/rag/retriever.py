"""Vector retrieval for the college knowledge base.

Scoring:
- When real embeddings exist, cosine similarity (numpy).
- Otherwise TF-IDF keyword scoring (pure Python, demo mode).

Results always return the source document title + chunk for citation.
"""

from __future__ import annotations

import math
import re
from collections import Counter

from sqlalchemy.orm import Session

from app.models import DocumentChunk
from app.rag.embeddings import embed, is_demo_embedding

_WORD_RE = re.compile(r"[a-z0-9]+")


def _cosine(a: list[float], b: list[float]) -> float:
    if not a or not b:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def _tfidf_score(query_terms: Counter, doc_terms: Counter, num_docs: int, df: Counter) -> float:
    score = 0.0
    for term, qcount in query_terms.items():
        if term not in doc_terms:
            continue
        tf = doc_terms[term] / (max(doc_terms.values()) or 1)
        idf = math.log((num_docs + 1) / (df.get(term, 0) + 1)) + 1
        score += (1 + math.log(qcount)) * tf * idf
    return score


def retrieve(
    db: Session,
    query: str,
    top_k: int = 4,
    user_id: int | None = None,
) -> list[dict]:
    """Return the most relevant document chunks for ``query``.

    Each item: {"chunk_id", "content", "document", "score", "demo"}.
    """
    chunks = db.query(DocumentChunk).all()
    if not chunks:
        return []

    use_embeddings = any(c.embedding for c in chunks) and not is_demo_embedding()

    if use_embeddings:
        qvec = embed([query])[0]
        scored: list[tuple[float, DocumentChunk]] = [
            (_cosine(qvec, chunk.embedding or []), chunk) for chunk in chunks
        ]
    else:
        query_terms = Counter(_WORD_RE.findall(query.lower()))
        doc_terms = [
            (chunk, Counter(_WORD_RE.findall(chunk.content.lower()))) for chunk in chunks
        ]
        df: Counter = Counter()
        for _c, terms in doc_terms:
            for term in terms:
                df[term] += 1
        num_docs = len(doc_terms)
        scored = [
            (_tfidf_score(query_terms, terms, num_docs, df), chunk)
            for chunk, terms in doc_terms
        ]

    scored.sort(key=lambda x: x[0], reverse=True)
    results = []
    for score, chunk in scored[:top_k]:
        if score <= 0:
            continue
        results.append(
            {
                "chunk_id": chunk.id,
                "content": chunk.content,
                "document": chunk.document.title if chunk.document else "Unknown",
                "score": round(score, 4),
                "demo": use_embeddings is False,
            }
        )
    return results


def format_sources(results: list[dict]) -> list[dict]:
    """Deduplicate sources by document name for citation in answers."""
    seen: set[str] = set()
    sources = []
    for r in results:
        name = r["document"]
        if name in seen:
            continue
        seen.add(name)
        sources.append({"title": name, "excerpt": r["content"][:240], "score": r["score"]})
    return sources
