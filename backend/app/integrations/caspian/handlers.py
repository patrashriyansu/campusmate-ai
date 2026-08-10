"""Caspian message handler — the single entry point for ALL channels.

Telegram, Discord and email messages arrive here with the same shape from
Caspian, are handled by the SAME CampusMate agent, and are replied to with
``message.reply`` — which automatically answers in the right place.
"""

from __future__ import annotations

import logging
import re

from sqlalchemy.orm import Session

from app.agent.agent import CampusMateAgent
from app.core.database import SessionLocal
from app.models import User
from app.services.user_service import find_user_by_external_id
from app.utils.helpers import channel_display_name, record_event, upsert_channel_connection

logger = logging.getLogger(__name__)

_LINK_RE = re.compile(r"^/link\s+(\S+@\S+)", re.I)

_FRIENDLY_ERROR = (
    "I'm having a temporary issue reaching my brain. Please try again in a moment."
)


def handle_incoming_message(message) -> None:
    """Caspian ``on_message`` handler (registered once in the gateway).

    ``message`` provides: ``channel``, ``text``, ``sender``,
    ``conversation_id``, ``message.reply(...)``.
    """
    channel = (message.channel or "unknown").lower()
    text = (message.text or "").strip()
    conversation_id = message.conversation_id
    sender = message.sender or {}
    external_id = (
        (sender.get("address") or "").strip()
        or (sender.get("id") or "").strip()
        or conversation_id
        or "unknown"
    )
    display_name = (sender.get("name") or sender.get("username") or "").strip()

    db = SessionLocal()
    created_guest = False
    try:
        user, conn = find_user_by_external_id(db, channel, external_id)

        if user is None:
            if conn is None or conn.user_id is None:
                user, conn, created_guest = _provision_guest(
                    db, channel, external_id, conversation_id, display_name
                )
            else:
                user = db.query(User).get(conn.user_id)

        # Link request: bind this channel identity to an existing account.
        link = _LINK_RE.match(text)
        if link:
            reply = _perform_link(db, user, conn, link.group(1), channel)
            try:
                message.reply(reply)
            except Exception as exc:  # noqa: BLE001
                logger.warning("reply failed: %s", exc)
            return

        agent = CampusMateAgent(db, user)
        result = agent.handle_text(
            text,
            channel=channel,
            external_conversation_id=conversation_id,
            external_id=external_id,
            sender=sender,
        )

        reply = result.reply
        if created_guest:
            reply = (
                f"👋 Hi! I'm **CampusMate**, your cross-channel student assistant on {channel_display_name(channel)}. "
                f"To link this chat to your CampusMate account (so I remember you on every channel), "
                f"reply with `/link your@email.com`.\n\n{reply}"
            )
            created_guest = False  # don't re-announce inside loop

        try:
            message.reply(reply)
        except Exception as exc:  # noqa: BLE001
            logger.warning("reply failed on %s: %s", channel, exc)

        record_event(db, "caspian_message", user_id=user.id, channel=channel,
                     payload={"conversation_id": conversation_id, "intent": result.intent})
    except Exception as exc:  # noqa: BLE001
        logger.exception("Caspian handler error on %s", channel)
        try:
            message.reply(_FRIENDLY_ERROR)
        except Exception:  # noqa: BLE001
            pass
    finally:
        db.close()


def _provision_guest(
    db: Session,
    channel: str,
    external_id: str,
    conversation_id: str,
    display_name: str,
) -> tuple[User, object, bool]:
    """Auto-create a guest CampusMate account for a brand-new channel contact."""
    import hashlib

    email = f"{channel}-{hashlib.sha1(external_id.encode('utf-8')).hexdigest()[:10]}@guest.campusmate.ai"
    user = User(email=email, full_name=display_name or channel.title(), hashed_password="!")
    db.add(user)
    db.commit()
    db.refresh(user)
    conn = upsert_channel_connection(
        db,
        channel=channel,
        external_id=external_id,
        conversation_id=conversation_id,
        display_name=display_name,
        user_id=user.id,
    )
    return user, conn, True


def _perform_link(
    db: Session, current_user: User, conn, email: str, channel: str
) -> str:
    """Bind the current channel identity to the account owning ``email``."""
    from app.models import User as UserModel

    email = email.lower()
    target = db.query(UserModel).filter(UserModel.email == email).first()
    if target is None:
        return (
            f"No CampusMate account found for **{email}**. "
            "Register on the dashboard first, then link again."
        )
    upsert_channel_connection(
        db,
        channel=channel,
        external_id=conn.external_id,
        conversation_id=conn.conversation_id,
        display_name=conn.display_name,
        user_id=target.id,
        replace_user=True,
    )
    return (
        f"Linked this {channel} chat to **{email}**. "
        "I'll now remember this conversation across all your channels. 🎉"
    )
