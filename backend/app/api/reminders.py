"""Reminders API."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import User
from app.schemas import ReminderCreate, ReminderOut
from app.services.reminder_service import (
    create_reminder,
    delete_reminder,
    list_reminders,
)
from app.utils.helpers import record_event

router = APIRouter(prefix="/api/reminders", tags=["reminders"])


@router.get("", response_model=list[ReminderOut])
def get_reminders(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[ReminderOut]:
    """List the student's reminders (newest first)."""
    return [ReminderOut.model_validate(r) for r in list_reminders(db, user.id)]


@router.post("", response_model=ReminderOut, status_code=status.HTTP_201_CREATED)
def add_reminder(
    body: ReminderCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReminderOut:
    """Create a reminder. Delivery happens via the background scheduler
    (through Caspian when configured)."""
    reminder = create_reminder(
        db,
        user_id=user.id,
        message=body.message,
        scheduled_at=body.scheduled_at,
        channel=body.channel,
        priority=body.priority,
        task_id=body.task_id,
    )
    record_event(db, "reminder_created", user_id=user.id, channel=body.channel,
                 payload={"reminder_id": reminder.id, "priority": body.priority})
    return ReminderOut.model_validate(reminder)


@router.delete("/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_reminder(
    reminder_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Delete a reminder."""
    if not delete_reminder(db, user.id, reminder_id):
        raise HTTPException(status_code=404, detail="Reminder not found")
