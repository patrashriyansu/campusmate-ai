"""Documents / RAG API: upload college documents and query the knowledge base."""

from __future__ import annotations

import os

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.models import Document, User
from app.rag.ingestion import ALLOWED_DOCUMENT_TYPES, ingest_document
from app.rag.retriever import format_sources, retrieve
from app.schemas import DocumentOut, RagQueryRequest, RagResult

router = APIRouter(prefix="/api/documents", tags=["documents"])

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads")


def _ext_allowlist() -> dict[str, str]:
    return {k: v for k, v in ALLOWED_DOCUMENT_TYPES.items()}


@router.post("/upload", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    title: str = Form(default=""),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentOut:
    """Upload a PDF/DOCX/TXT college document into the knowledge base."""
    ext = (file.filename or "").rsplit(".", 1)[-1].lower()
    if ext not in _ext_allowlist():
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file type. Allowed: {', '.join(sorted(_ext_allowlist()))}",
        )

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    safe_name = os.path.basename(file.filename or f"document.{ext}")
    dest = os.path.join(UPLOAD_DIR, safe_name)

    size = 0
    with open(dest, "wb") as out:
        while chunk := await file.read(1_048_576):
            size += len(chunk)
            if size > settings.max_upload_size_bytes:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"File too large (max {settings.max_upload_size_bytes // (1024 * 1024)} MB)",
                )
            out.write(chunk)

    try:
        doc = ingest_document(
            db,
            title=title.strip() or os.path.splitext(safe_name)[0].replace("_", " ").title(),
            filename=safe_name,
            file_type=ext,
            file_path=dest,
            user_id=user.id,
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Could not extract text from this file: {exc}",
        ) from exc
    return DocumentOut.model_validate(doc)


@router.get("", response_model=list[DocumentOut])
def list_documents(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[DocumentOut]:
    """List documents the student uploaded (or global/admin docs)."""
    docs = (
        db.query(Document)
        .filter((Document.user_id == user.id) | (Document.user_id.is_(None)))
        .order_by(Document.created_at.desc())
        .all()
    )
    return [DocumentOut.model_validate(d) for d in docs]


@router.post("/query", response_model=RagResult)
def query_documents(
    body: RagQueryRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RagResult:
    """Query the knowledge base. Returns an answer with cited sources."""
    query = body.query.strip()
    if not query:
        raise HTTPException(status_code=400, detail="query is required")
    results = retrieve(db, query, top_k=4, user_id=user.id)
    sources = format_sources(results)
    if not results:
        answer = "I couldn't find that information in the available college documents. Ask the placement cell or admin for details."
    else:
        answer = "Here's what I found from the college knowledge base:"
        for r in results[:2]:
            answer += f"\n\n• ({r['document']}) {r['content'][:240]}..."
    return RagResult(query=query, answer=answer, sources=sources, demo_mode=settings.is_demo_mode)
