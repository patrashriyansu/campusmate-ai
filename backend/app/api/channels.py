"""Channels API: report Caspian connection status (no secrets exposed)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.integrations.caspian.channels import get_channel_statuses
from app.models import User
from app.schemas import ChannelsResponse, LinkChannelRequest
from app.services.user_service import link_channel_to_user

router = APIRouter(prefix="/api/channels", tags=["channels"])


@router.get("", response_model=ChannelsResponse)
def channels(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChannelsResponse:
    """Return status per supported channel for the authenticated student."""
    statuses = get_channel_statuses()
    # Check if this specific user has linked channels
    for entry in statuses:
        ch = entry["channel"]
        conn = (
            db.query(__import__("app.models", fromlist=["ChannelConnection"]).ChannelConnection)
            .filter_by(user_id=user.id, channel=ch)
            .first()
        )
        if conn:
            entry["status"] = "connected"
            entry["detail"] = f"Linked: {conn.external_id}"
    return ChannelsResponse(demo_mode=settings.is_demo_mode, channels=statuses)


@router.post("/link")
def link_channel(
    body: LinkChannelRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Link a Telegram Chat ID/username, Discord ID, or Email to the current user."""
    link_channel_to_user(
        db,
        user_id=user.id,
        channel=body.channel,
        external_id=body.external_id.strip(),
        display_name=body.external_id.strip(),
    )
    return {
        "status": "connected",
        "message": f"Successfully linked {body.channel} account: {body.external_id}",
    }

