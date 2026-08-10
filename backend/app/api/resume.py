"""Resume analyzer API: upload a resume and get an analysis."""

from __future__ import annotations

import os

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.models import User
from app.schemas import ResumeOut
from app.services.resume_service import (
    ALLOWED_RESUME_TYPES,
    analyze_resume_text,
    extract_text,
    latest_resume,
    save_analysis,
)

router = APIRouter(prefix="/api/resume", tags=["resume"])

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads", "resumes")


@router.post("/analyze", response_model=ResumeOut)
async def analyze_resume(
    file: UploadFile = File(...),
    target_role: str = Form(default="Software Engineer"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResumeOut:
    """Upload a resume (PDF/DOCX/TXT) and return an ATS-style analysis."""
    ext = (file.filename or "").rsplit(".", 1)[-1].lower()
    if ext not in ALLOWED_RESUME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file type. Allowed: {', '.join(sorted(ALLOWED_RESUME_TYPES))}",
        )

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    safe_name = os.path.basename(file.filename or f"resume.{ext}")
    dest = os.path.join(UPLOAD_DIR, safe_name)

    size = 0
    with open(dest, "wb") as out:
        while chunk := await file.read(1_048_576):
            size += len(chunk)
            if size > settings.max_upload_size_bytes:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail="File too large",
                )
            out.write(chunk)

    try:
        text = extract_text(dest, ext)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Could not extract text from this resume: {exc}",
        ) from exc

    if len(text.strip()) < 20:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="The file doesn't contain enough text to analyze.",
        )

    analysis = analyze_resume_text(text, target_role)
    resume = save_analysis(
        db,
        user_id=user.id,
        filename=safe_name,
        file_type=ext,
        file_path=dest,
        extracted_text=text,
        analysis=analysis,
    )
    return ResumeOut.model_validate(resume)


@router.get("/latest", response_model=ResumeOut)
def get_latest_resume(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> ResumeOut:
    """Return the latest resume analysis for the student."""
    resume = latest_resume(db, user.id)
    if resume is None:
        raise HTTPException(status_code=404, detail="No resume uploaded yet")
    return ResumeOut.model_validate(resume)
