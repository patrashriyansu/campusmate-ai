"""Shared helpers used across services."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import AnalyticsEvent, ChannelConnection, Conversation, Message

# Standard JSON column defaults for SQLite vs PostgreSQL.
EMPTY_LIST: list[Any] = []
EMPTY_DICT: dict[str, Any] = {}

_ARTICLE_WORDS = {"a", "an", "the", "my", "our", "your", "to", "for", "me", "us", "please", "pls", "add", "create", "set", "schedule", "remind"}


def strip_leading_articles(title: str) -> str:
    """Remove filler words from the start of a task/reminder title."""
    words = title.split()
    while words and words[0].lower() in _ARTICLE_WORDS:
        words = words[1:]
    return " ".join(words).strip() or title.strip()


def record_event(
    db: Session,
    event_type: str,
    user_id: int | None = None,
    channel: str = "",
    payload: dict[str, Any] | None = None,
) -> None:
    """Append an analytics event (fire-and-forget; never raises)."""
    try:
        db.add(
            AnalyticsEvent(
                event_type=event_type,
                user_id=user_id,
                channel=channel,
                payload=payload or {},
            )
        )
        db.commit()
    except Exception:
        db.rollback()


def resolve_channel_connection(
    db: Session, channel: str, external_id: str
) -> ChannelConnection | None:
    """Find a channel connection by channel + external identity."""
    if not external_id:
        return None
    return (
        db.query(ChannelConnection)
        .filter(
            ChannelConnection.channel == channel.lower(),
            ChannelConnection.external_id == external_id,
        )
        .first()
    )


def upsert_channel_connection(
    db: Session,
    *,
    channel: str,
    external_id: str,
    conversation_id: str | None,
    display_name: str = "",
    user_id: int | None = None,
    replace_user: bool = False,
) -> ChannelConnection:
    """Create or update the mapping from a channel contact to a user.

    ``replace_user`` rebinds an existing (e.g. guest-owned) connection to a
    different account — used when a student links a channel to their account.
    """
    conn = resolve_channel_connection(db, channel, external_id)
    if conn is None:
        conn = ChannelConnection(
            channel=channel.lower(),
            external_id=external_id,
            conversation_id=conversation_id,
            display_name=display_name or "",
            user_id=user_id,
            verified=user_id is not None,
        )
        db.add(conn)
    else:
        if conversation_id:
            conn.conversation_id = conversation_id
        if display_name and not conn.display_name:
            conn.display_name = display_name
        if replace_user and user_id is not None:
            conn.user_id = user_id
            conn.verified = True
        elif user_id is not None and conn.user_id is None:
            conn.user_id = user_id
            conn.verified = True
    db.commit()
    db.refresh(conn)
    return conn


def get_or_create_conversation(
    db: Session, *, user_id: int, channel: str, external_conversation_id: str
) -> Conversation:
    """Fetch (or create) a Conversation keyed on the stable Caspian thread id."""
    conv = (
        db.query(Conversation)
        .filter(Conversation.external_conversation_id == external_conversation_id)
        .first()
    )
    if conv is None:
        conv = Conversation(
            user_id=user_id,
            channel=channel,
            external_conversation_id=external_conversation_id,
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)
    return conv


def get_recent_user_messages(
    db: Session, user_id: int, limit: int = 12
) -> list[Message]:
    """Recent messages across ALL channels for one user (cross-channel memory)."""
    return (
        db.query(Message)
        .join(Conversation, Message.conversation_id == Conversation.id)
        .filter(Conversation.user_id == user_id)
        .order_by(Message.id.desc())
        .limit(limit)
        .all()
    )


def compact_context(db: Session, user_id: int, limit: int = 8) -> str:
    """A compact, channel-agnostic transcript for prompt injection.

    This is the heart of cross-channel continuity: it pulls the student's
    latest messages from every channel (Telegram, Discord, email, dashboard)
    so a question asked on Discord can reference facts stated on Telegram.
    """
    msgs = get_recent_user_messages(db, user_id, limit=limit)
    if not msgs:
        return ""
    lines = []
    for m in reversed(msgs):
        channel = m.channel or "unknown"
        if m.role == "user":
            lines.append(f"[{channel}] user: {m.content}")
        else:
            lines.append(f"[{channel}] assistant: {m.content[:400]}")
    return "\n".join(lines)


def channel_display_name(channel: str) -> str:
    mapping = {
        "telegram": "Telegram",
        "discord": "Discord",
        "email": "Email",
        "dashboard": "Web Dashboard",
    }
    return mapping.get(channel, channel)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)
