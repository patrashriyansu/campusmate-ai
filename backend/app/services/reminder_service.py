"""Reminder service: persistence + due-reminder discovery.

Actual delivery happens through the notification service (which talks to
Caspian when configured). The service never fakes a delivery: a reminder is
only marked ``sent`` after ``notification_service.deliver_reminder`` reports
success.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models import Reminder


def create_reminder(
    db: Session,
    *,
    user_id: int,
    message: str,
    scheduled_at: datetime,
    channel: str = "telegram",
    priority: str = "medium",
    task_id: int | None = None,
    conversation_id: str | None = None,
) -> Reminder:
    reminder = Reminder(
        user_id=user_id,
        message=message,
        scheduled_at=scheduled_at,
        channel=channel,
        priority=priority,
        task_id=task_id,
        conversation_id=conversation_id,
        status="scheduled",
    )
    db.add(reminder)
    db.commit()
    db.refresh(reminder)
    return reminder


def list_reminders(db: Session, user_id: int, status: str | None = None) -> list[Reminder]:
    q = db.query(Reminder).filter(Reminder.user_id == user_id)
    if status:
        q = q.filter(Reminder.status == status)
    return q.order_by(Reminder.scheduled_at.desc()).all()


def get_reminder(db: Session, user_id: int, reminder_id: int) -> Reminder | None:
    return (
        db.query(Reminder)
        .filter(Reminder.id == reminder_id, Reminder.user_id == user_id)
        .first()
    )


def delete_reminder(db: Session, user_id: int, reminder_id: int) -> bool:
    reminder = get_reminder(db, user_id, reminder_id)
    if reminder is None:
        return False
    db.delete(reminder)
    db.commit()
    return True


def due_reminders(db: Session, now: datetime | None = None) -> list[Reminder]:
    """Reminders whose time has come and which have not been processed."""
    now = now or datetime.now(timezone.utc)
    return (
        db.query(Reminder)
        .filter(Reminder.status == "scheduled", Reminder.scheduled_at <= now)
        .order_by(Reminder.scheduled_at.asc())
        .all()
    )


def mark_reminder(
    db: Session, reminder: Reminder, *, status: str, delivered_at: datetime | None = None, error: str = ""
) -> None:
    reminder.status = status
    reminder.error = error
    if delivered_at is not None:
        reminder.delivered_at = delivered_at
    db.commit()
