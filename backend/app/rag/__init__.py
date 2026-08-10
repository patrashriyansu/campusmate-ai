"""Retrieval-Augmented Generation for the college knowledge base."""

from app.rag.embeddings import embed, is_demo_embedding
from app.rag.ingestion import (
    ALLOWED_DOCUMENT_TYPES,
    chunk_text,
    ensure_seed_documents,
    extract_document_text,
    ingest_document,
)
from app.rag.retriever import format_sources, retrieve

__all__ = [
    "ALLOWED_DOCUMENT_TYPES",
    "chunk_text",
    "embed",
    "ensure_seed_documents",
    "extract_document_text",
    "format_sources",
    "ingest_document",
    "is_demo_embedding",
    "retrieve",
]
