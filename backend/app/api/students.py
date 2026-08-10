"""Student profile API."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import User
from app.schemas import StudentProfileOut, StudentProfileUpdate
from app.services.user_service import get_or_create_profile, update_profile

router = APIRouter(prefix="/api/students", tags=["students"])


@router.get("/me", response_model=StudentProfileOut)
def get_my_profile(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> StudentProfileOut:
    """Return the student profile for the authenticated user."""
    profile = get_or_create_profile(db, user.id)
    return StudentProfileOut.model_validate(profile)


@router.put("/me", response_model=StudentProfileOut)
def update_my_profile(
    body: StudentProfileUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StudentProfileOut:
    """Update the student profile (partial update allowed)."""
    fields = body.model_dump(exclude_unset=True)
    profile = update_profile(db, user.id, fields)
    return StudentProfileOut.model_validate(profile)
