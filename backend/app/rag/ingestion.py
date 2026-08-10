"""Document ingestion: extract text, chunk it, embed it, store it."""

from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models import Document, DocumentChunk
from app.rag.embeddings import embed

ALLOWED_DOCUMENT_TYPES = {"pdf": "application/pdf", "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "txt": "text/plain"}
MAX_CHUNK_CHARS = 900
OVERLAP_CHARS = 120


@dataclass
class ExtractedDocument:
    title: str
    filename: str
    file_type: str
    content_hash: str
    text: str


def extract_document_text(file_path: str, file_type: str) -> str:
    """Extract plain text from an uploaded college document."""
    if file_type == "pdf":
        from pypdf import PdfReader

        reader = PdfReader(file_path)
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if file_type == "docx":
        import docx

        document = docx.Document(file_path)
        return "\n".join(p.text for p in document.paragraphs)
    if file_type == "txt":
        with open(file_path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    raise ValueError(f"Unsupported document type: {file_type}")


def chunk_text(text: str, max_chars: int = MAX_CHUNK_CHARS, overlap: int = OVERLAP_CHARS) -> list[str]:
    """Split text into overlapping chunks, preferring paragraph boundaries."""
    text = re.sub(r"\n{3,}", "\n\n", text.strip())
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks: list[str] = []
    current = ""
    for para in paragraphs:
        if len(para) > max_chars:
            for start in range(0, len(para), max_chars - overlap):
                chunks.append(para[start : start + max_chars])
            continue
        if len(current) + len(para) + 2 <= max_chars:
            current = f"{current}\n\n{para}" if current else para
        else:
            if current:
                chunks.append(current)
            current = para
    if current:
        chunks.append(current)
    if not chunks and text:
        chunks.append(text[:max_chars])
    return chunks


def ingest_document(
    db: Session,
    *,
    title: str,
    filename: str,
    file_type: str,
    file_path: str,
    user_id: int | None = None,
) -> Document:
    """Ingest an uploaded document into the vector store."""
    text = extract_document_text(file_path, file_type)
    content_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()

    existing = db.query(Document).filter(Document.content_hash == content_hash).first()
    if existing is not None:
        return existing

    chunks = chunk_text(text)
    vectors = embed(chunks) if chunks else []

    document = Document(
        user_id=user_id,
        title=title,
        filename=filename,
        file_type=file_type,
        file_path=file_path,
        content_hash=content_hash,
    )
    db.add(document)
    db.flush()
    for idx, (chunk, vector) in enumerate(zip(chunks, vectors)):
        db.add(
            DocumentChunk(
                document_id=document.id,
                chunk_index=idx,
                content=chunk,
                embedding=vector,
            )
        )
    db.commit()
    db.refresh(document)
    return document


def ensure_seed_documents(db: Session, data_dir: str) -> list[Document]:
    """Ingest any documents found in ``data/documents`` at startup."""
    ingested: list[Document] = []
    if not os.path.isdir(data_dir):
        return ingested
    for entry in sorted(os.listdir(data_dir)):
        path = os.path.join(data_dir, entry)
        if not os.path.isfile(path):
            continue
        ext = os.path.splitext(entry)[1].lstrip(".").lower()
        if ext not in ALLOWED_DOCUMENT_TYPES:
            continue
        try:
            doc = ingest_document(
                db,
                title=os.path.splitext(entry)[0].replace("_", " ").title(),
                filename=entry,
                file_type=ext,
                file_path=path,
                user_id=None,
            )
            ingested.append(doc)
        except Exception as exc:  # noqa: BLE001 - never block startup
            print(f"[seed] failed to ingest {entry}: {exc}")
    return ingested
