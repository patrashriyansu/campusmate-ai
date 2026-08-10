"""Chat API: single entry point for dashboard chat (same agent as Caspian)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.agent.agent import CampusMateAgent
from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import Conversation, Message, User
from app.schemas import ChatHistoryItem, ChatHistoryResponse, ChatRequest, ChatResponse
from app.utils.helpers import record_event

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
def chat(
    body: ChatRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatResponse:
    """Send a message to CampusMate. Uses the exact same agent pipeline as
    the Caspian channels, so dashboard context is shared with Telegram etc."""
    agent = CampusMateAgent(db, user)
    result = agent.handle_text(
        body.message,
        channel=body.channel if body.channel in ("telegram", "discord", "email", "dashboard") else "dashboard",
        external_conversation_id=f"dashboard:{user.id}",
    )
    return ChatResponse(
        reply=result.reply,
        intent=result.intent,
        tools_used=result.tools_used,
        channel=body.channel,
        demo_mode=result.demo_mode,
        sources=result.sources,
        conversation_id=result.conversation_id,
    )


@router.get("/history", response_model=ChatHistoryResponse)
def chat_history(
    limit: int = Query(default=50, ge=1, le=200),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatHistoryResponse:
    """Recent messages across all channels for this student."""
    convs = (
        db.query(Conversation)
        .filter(Conversation.user_id == user.id)
        .order_by(Conversation.updated_at.desc())
        .all()
    )
    conv_ids = [c.id for c in convs] or [-1]
    messages = (
        db.query(Message)
        .filter(Message.conversation_id.in_(conv_ids))
        .order_by(Message.id.desc())
        .limit(limit)
        .all()
    )
    items = [
        ChatHistoryItem(
            id=m.id,
            role=m.role,
            content=m.content,
            channel=m.channel,
            intent=m.intent,
            created_at=m.created_at,
        )
        for m in reversed(messages)
    ]
    return ChatHistoryResponse(items=items, total=len(items))
