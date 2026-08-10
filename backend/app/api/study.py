"""Study plans API."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import User
from app.schemas import StudyPlanCreate, StudyPlanOut, StudyPlanUpdate
from app.services.study_service import (
    create_study_plan,
    delete_study_plan,
    get_study_plan,
    list_study_plans,
    update_study_plan,
)
from app.utils.helpers import record_event

router = APIRouter(prefix="/api/study-plans", tags=["study"])


@router.get("", response_model=list[StudyPlanOut])
def get_plans(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[StudyPlanOut]:
    """List the student's study plans (newest first)."""
    return [StudyPlanOut.model_validate(p) for p in list_study_plans(db, user.id)]


@router.post("", response_model=StudyPlanOut, status_code=status.HTTP_201_CREATED)
def add_plan(
    body: StudyPlanCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StudyPlanOut:
    """Generate and store a study plan."""
    plan = create_study_plan(
        db,
        user_id=user.id,
        subjects=body.subjects,
        exam_dates=body.exam_dates,
        daily_hours=body.daily_hours,
        start_date=body.start_date,
        title=body.title,
        goal=body.goal,
    )
    record_event(db, "study_plan_created", user_id=user.id, channel="dashboard",
                 payload={"plan_id": plan.id, "days": len(plan.plan.get("days", []))})
    return StudyPlanOut.model_validate(plan)


@router.put("/{plan_id}", response_model=StudyPlanOut)
def edit_plan(
    plan_id: int,
    body: StudyPlanUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StudyPlanOut:
    """Update an existing study plan."""
    plan = update_study_plan(
        db,
        user_id=user.id,
        plan_id=plan_id,
        fields=body.model_dump(exclude_unset=True),
    )
    if plan is None:
        raise HTTPException(status_code=404, detail="Study plan not found")
    return StudyPlanOut.model_validate(plan)


@router.delete("/{plan_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_plan(
    plan_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Delete a study plan."""
    if not delete_study_plan(db, user.id, plan_id):
        raise HTTPException(status_code=404, detail="Study plan not found")
