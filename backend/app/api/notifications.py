"""Notifications API: trigger Smart Reach (cross-channel delivery)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.integrations.notifications.service import NotificationService
from app.models import Notification, User
from app.schemas import NotificationOut, SmartReachRequest
from app.utils.helpers import record_event

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


@router.post("/smart-reach")
def smart_reach(
    body: SmartReachRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Route a message to the best channel(s) via Caspian (Smart Reach).

    Returns the delivery outcome — never claims success that didn't happen.
    """
    svc = NotificationService()
    result = svc.send_smart(db, user_id=user.id, message=body.message, title=body.title)
    record_event(db, "smart_reach_api", user_id=user.id, channel=",".join(result["channels"]),
                 payload={"ok": "Sent" in result["reply"]})
    return result


@router.get("", response_model=list[NotificationOut])
def list_notifications(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[NotificationOut]:
    """List the student's notifications."""
    notifications = (
        db.query(Notification)
        .filter(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc())
        .all()
    )
    return [NotificationOut.model_validate(n) for n in notifications]
