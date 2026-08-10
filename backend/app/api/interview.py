"""Interview preparation API: start a mock interview and answer questions."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import User
from app.schemas import (
    InterviewAnswerOut,
    InterviewAnswerRequest,
    InterviewOut,
    InterviewStartRequest,
)
from app.services.interview_service import (
    current_question,
    evaluate_answer,
    latest_active_session,
    start_session,
)

router = APIRouter(prefix="/api/interview", tags=["interview"])


@router.post("/start", response_model=InterviewOut)
def start_interview(
    body: InterviewStartRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InterviewOut:
    """Start a mock interview. Uses profile defaults when fields are empty."""
    session = start_session(
        db,
        user_id=user.id,
        company=body.company,
        role=body.role,
        experience_level=body.experience_level,
    )
    return InterviewOut.model_validate(session)


@router.post("/answer", response_model=InterviewAnswerOut)
def answer_question(
    body: InterviewAnswerRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InterviewAnswerOut:
    """Submit an answer; the agent scores it and returns the next question."""
    session = latest_active_session(db, user.id)
    if session is None or session.id != body.session_id:
        raise HTTPException(status_code=404, detail="No active interview session found")
    asked = current_question(session) or ""
    result = evaluate_answer(db, session, body.answer)
    return InterviewAnswerOut(
        question=asked,
        answer=body.answer,
        score=result["score"],
        feedback=result["feedback"],
        improvement=result["improvement"],
        next_question=result["next_question"],
        session_status=result["session_status"],
        question_index=result["question_index"],
    )


@router.get("/active", response_model=InterviewOut)
def active_interview(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> InterviewOut:
    """Return the student's active interview session, if any."""
    session = latest_active_session(db, user.id)
    if session is None:
        raise HTTPException(status_code=404, detail="No active interview session")
    return InterviewOut.model_validate(session)
