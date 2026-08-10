"""Analytics aggregation service."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import (
    AnalyticsEvent,
    Conversation,
    Message,
    Reminder,
    StudyPlan,
    Task,
    User,
)


def get_analytics(db: Session, user_id: int | None = None) -> dict:
    now = datetime.now(timezone.utc)

    def _count(model, **filters) -> int:
        q = db.query(func.count(model.id))
        if user_id is not None and hasattr(model, "user_id"):
            q = q.filter(model.user_id == user_id)
        for k, v in filters.items():
            q = q.filter(getattr(model, k) == v)
        return q.scalar() or 0

    conv_ids = []
    if user_id is not None:
        conv_ids = [c.id for c in db.query(Conversation.id).filter(Conversation.user_id == user_id).all()] or [-1]

    total_messages = 0
    if user_id is not None:
        total_messages = db.query(func.count(Message.id)).filter(Message.conversation_id.in_(conv_ids)).scalar() or 0
    else:
        total_messages = _count(Message)

    ai_requests = _count(AnalyticsEvent, event_type="ai_request")

    avg_response_seconds: float | None = None
    msg_query = db.query(Message).order_by(Message.conversation_id, Message.id)
    if user_id is not None:
        msg_query = msg_query.filter(Message.conversation_id.in_(conv_ids))
    messages = msg_query.all()
    diffs: list[float] = []
    for prev, cur in zip(messages, messages[1:]):
        if (
            prev.role == "user"
            and cur.role == "assistant"
            and prev.conversation_id == cur.conversation_id
        ):
            td = cur.created_at - prev.created_at
            if td is not None:
                secs = td.total_seconds()
                if 0 < secs < 600:
                    diffs.append(secs)
    if diffs:
        avg_response_seconds = round(sum(diffs) / len(diffs), 2)

    channel_q = db.query(Message.channel, func.count(Message.id))
    if user_id is not None:
        channel_q = channel_q.filter(Message.conversation_id.in_(conv_ids))
    messages_by_channel: dict[str, int] = dict(channel_q.group_by(Message.channel).all())

    task_q = db.query(Task.status, func.count(Task.id))
    if user_id is not None:
        task_q = task_q.filter(Task.user_id == user_id)
    tasks_by_status: dict[str, int] = dict(task_q.group_by(Task.status).all())

    cutoff = now - timedelta(days=7)
    day_q = db.query(func.date(Message.created_at), func.count(Message.id)).filter(Message.created_at >= cutoff)
    if user_id is not None:
        day_q = day_q.filter(Message.conversation_id.in_(conv_ids))
    rows = day_q.group_by(func.date(Message.created_at)).all()

    by_day = {str(d): c for d, c in rows}
    messages_last_7_days: list[dict] = []
    for i in range(6, -1, -1):
        day = (now - timedelta(days=i)).date().isoformat()
        messages_last_7_days.append({"date": day, "count": by_day.get(day, 0)})

    return {
        "total_conversations": _count(Conversation),
        "total_messages": total_messages,
        "active_students": _count(User, is_active=True),
        "tasks_created": _count(Task),
        "tasks_completed": _count(Task, status="completed"),
        "reminders_created": _count(Reminder),
        "reminders_sent": _count(Reminder, status="sent"),
        "study_plans_created": _count(StudyPlan),
        "ai_requests": ai_requests,
        "avg_response_seconds": avg_response_seconds,
        "messages_by_channel": messages_by_channel,
        "tasks_by_status": tasks_by_status,
        "messages_last_7_days": messages_last_7_days,
    }

