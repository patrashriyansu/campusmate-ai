"""RAG tests: ingestion, chunking and retrieval."""

from __future__ import annotations

import os
import tempfile

from app.rag.ingestion import chunk_text, ingest_document
from app.rag.retriever import format_sources, retrieve

SAMPLE_TEXT = (
    "Internship Registration Guidelines\n\n"
    "To register for an internship, students must submit the following documents:\n"
    "- Resume\n- Student ID card\n- Internship offer letter\n- No Objection Certificate (NOC)\n"
    "All documents must be scanned and uploaded in the placement portal before the deadline.\n\n"
    "The internship must be at least 8 weeks long and approved by the placement cell."
)


def test_chunking_respects_limit():
    chunks = chunk_text("a" * 2000)
    assert all(len(c) <= 900 for c in chunks)
    assert len(chunks) >= 2


def test_chunking_keeps_paragraphs():
    chunk = chunk_text("Paragraph one.\n\nParagraph two.\n\nParagraph three.")
    assert len(chunk) == 1
    for para in ("Paragraph one.", "Paragraph two.", "Paragraph three."):
        assert para in chunk[0]


def test_ingest_and_retrieve(db):
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as fh:
        fh.write(SAMPLE_TEXT)
        path = fh.name
    try:
        doc = ingest_document(
            db,
            title="Internship Guidelines",
            filename="internship_guidelines.txt",
            file_type="txt",
            file_path=path,
            user_id=None,
        )
        assert doc.id is not None
        assert len(doc.chunks) >= 1

        results = retrieve(db, "what documents are needed for internship registration", top_k=3)
        assert results, "no retrieval results"
        assert any("NOC" in r["content"] or "Resume" in r["content"] for r in results)

        sources = format_sources(results)
        assert sources[0]["title"] == "Internship Guidelines"
    finally:
        os.unlink(path)


def test_retrieve_empty_knowledge_base(db):
    assert retrieve(db, "anything") == []
