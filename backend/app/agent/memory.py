"""Conversation memory for CampusMate.

A thin abstraction over the message store that emphasises CROSS-CHANNEL
continuity: a student's memory is the union of their messages on every
channel, so context carries from Telegram to Discord to email.
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models import Conversation, Message
from app.utils.helpers import (
    compact_context,
    get_or_create_conversation,
    get_recent_user_messages,
)


@dataclass
class MemoryResult:
    context: str
    message_count: int
    conversations: list[Conversation]


class ConversationMemory:
    """Persist messages and build cross-channel context for the agent."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def store(
        self,
        *,
        user_id: int,
        channel: str,
        external_conversation_id: str,
        role: str,
        content: str,
        intent: str = "",
    ) -> tuple[Message, Conversation]:
        """Persist one message and return (message, conversation)."""
        conversation = get_or_create_conversation(
            self.db,
            user_id=user_id,
            channel=channel,
            external_conversation_id=external_conversation_id,
        )
        message = Message(
            conversation_id=conversation.id,
            user_id=user_id,
            role=role,
            content=content,
            channel=channel,
            intent=intent,
        )
        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)
        return message, conversation

    def build_context(self, user_id: int, limit: int = 8) -> str:
        """Compact transcript of the student's latest messages across channels."""
        return compact_context(self.db, user_id, limit=limit)

    def recent_messages(self, user_id: int, limit: int = 20) -> list[Message]:
        return get_recent_user_messages(self.db, user_id, limit=limit)
