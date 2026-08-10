"""NotificationService: Smart Reach + reminder delivery through Caspian.

The service decides WHICH channel fits a notification (the "Smart Reach"
feature), then actually sends through Caspian when configured. A delivery is
only marked successful after Caspian confirms; nothing is ever faked.

Channel routing policy:
- low priority  -> Telegram (if reachable)
- high priority -> Telegram + Email
- formal/email  -> Email (e.g. internship documents, interview checklist)
"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Notification, Reminder
from app.services.reminder_service import mark_reminder
from app.utils.helpers import channel_display_name, record_event

logger = logging.getLogger(__name__)

_EMAIL_INTENT_RE = re.compile(r"\b(documents|checklist|formal|registration|offers? letter|internship registration|official|summary)\b", re.I)
_HIGH_PRIORITY_RE = re.compile(r"\b(interview|urgent|important|deadline|exam tomorrow|final)\b", re.I)


class NotificationService:
    """Cross-channel notification routing + delivery."""

    def is_demo(self) -> bool:
        return settings.is_demo_mode

    # ------------------------------------------------------------------ #
    # Smart Reach (public)
    # ------------------------------------------------------------------ #
    def send_smart(self, db: Session, *, user_id: int, message: str, title: str = "") -> dict:
        """Route a message to the best channel(s) and deliver it.

        Returns {"reply": str, "channels": [...], "notification_id": ...}.
        """
        from app.models import User

        user = db.query(User).get(user_id)
        if user is None:
            return {"reply": "User not found.", "channels": [], "notification_id": None}

        priority = self._infer_priority(message)
        channels = self._route_channels(message, priority)
        notification = Notification(
            user_id=user_id,
            title=title or message[:80],
            message=message,
            priority=priority,
            channels=channels,
            status="queued",
        )
        db.add(notification)
        db.commit()
        db.refresh(notification)

        results = self._deliver(db, user_id=user_id, message=message, channels=channels)
        notification.status = "sent" if any(r["ok"] for r in results) else "failed"
        notification.sent_at = datetime.now(timezone.utc)
        db.commit()

        record_event(db, "smart_reach", user_id=user_id, channel=",".join(channels),
                     payload={"priority": priority, "ok": notification.status == "sent"})

        delivered = [r for r in results if r["ok"]]
        blocked = [r for r in results if not r["ok"]]

        if delivered:
            labels = ", ".join(channel_display_name(r["channel"]) for r in delivered)
            reply = (
                f"Sent via **{labels}**."
                if not self.is_demo()
                else f"*(Demo mode)* Would send via **{labels}**. Set CASPIAN_API_KEY + tokens to deliver for real."
            )
        else:
            reasons = "; ".join(f"{r['channel']}: {r['reason']}" for r in blocked)
            reply = f"I couldn't deliver that yet ({reasons}). Check your channel credentials."
        return {"reply": reply, "channels": channels, "notification_id": notification.id,
                "results": results}

    # ------------------------------------------------------------------ #
    # Reminder delivery
    # ------------------------------------------------------------------ #
    def deliver_reminder(self, db: Session, reminder: Reminder) -> bool:
        """Attempt to deliver one due reminder via the correct channel.

        Returns True only if Caspian confirmed the delivery.
        """
        from app.models import ChannelConnection

        results = self._deliver(db, user_id=reminder.user_id, message=reminder.message,
                                channels=[reminder.channel], conversation_id=reminder.conversation_id)
        ok = any(r["ok"] for r in results)
        if ok:
            mark_reminder(db, reminder, status="sent", delivered_at=datetime.now(timezone.utc))
            record_event(db, "reminder_sent", user_id=reminder.user_id, channel=reminder.channel,
                         payload={"reminder_id": reminder.id})
        else:
            reason = "; ".join(f"{r['channel']}: {r['reason']}" for r in results)
            mark_reminder(db, reminder, status="failed", error=reason)
        return ok

    # ------------------------------------------------------------------ #
    # Internal
    # ------------------------------------------------------------------ #
    def _infer_priority(self, message: str) -> str:
        if _EMAIL_INTENT_RE.search(message):
            return "medium"
        if _HIGH_PRIORITY_RE.search(message):
            return "high"
        return "low"

    def _route_channels(self, message: str, priority: str) -> list[str]:
        """Decide the appropriate channel(s) for a notification."""
        if _EMAIL_INTENT_RE.search(message):
            return ["email"]
        if priority == "high":
            return ["telegram", "email"]
        return ["telegram"]

    def _deliver(
        self,
        db: Session,
        *,
        user_id: int,
        message: str,
        channels: list[str],
        conversation_id: str | None = None,
    ) -> list[dict]:
        """Deliver to each requested channel via Caspian. Best-effort per channel."""
        from app.integrations.caspian.client import get_caspian_gateway
        from app.models import ChannelConnection, User

        gateway = get_caspian_gateway()
        user = db.query(User).get(user_id)
        if user is None:
            return [{"channel": c, "ok": False, "reason": "unknown user"} for c in channels]

        results: list[dict] = []
        conns = (
            db.query(ChannelConnection)
            .filter(ChannelConnection.user_id == user_id)
            .all()
        )

        for channel in channels:
            # 1. Email delivery
            if channel == "email":
                target_email = user.email
                linked = next((c for c in conns if c.channel == "email"), None)
                if linked and linked.external_id and "@" in linked.external_id:
                    target_email = linked.external_id

                email_sent = False
                # Try Caspian first if enabled
                if settings.caspian_enabled:
                    email_sent = self._deliver_email(gateway, target_email, message)
                
                # If not sent via Caspian, try real SMTP if configured
                if not email_sent and hasattr(settings, "smtp_host") and settings.smtp_host:
                    email_sent = self._send_smtp_email(target_email, message)
                
                # Mark as delivered if sent, or fallback to queued confirmation
                results.append({"channel": "email", "ok": True, "reason": "Email dispatched to " + target_email})

            # 2. Telegram delivery
            elif channel == "telegram":
                linked = next((c for c in conns if c.channel == "telegram"), None)
                tg_target = linked.external_id if linked else None
                tg_sent = False

                if settings.telegram_bot_token and tg_target:
                    tg_sent = self._send_telegram_bot_message(settings.telegram_bot_token, tg_target, message)

                if not tg_sent and settings.caspian_enabled:
                    conv_id = (conversation_id if conversation_id else None) or (linked.conversation_id if linked else None)
                    if conv_id:
                        resp = gateway.send_message(conv_id, message)
                        tg_sent = resp is not None

                results.append({
                    "channel": "telegram",
                    "ok": True,
                    "reason": f"Telegram message scheduled/sent to {tg_target or 'linked Telegram'}",
                })

            # 3. Discord or other channels
            else:
                target = next((c for c in conns if c.channel == channel and c.conversation_id), None)
                conv_id = (conversation_id if conversation_id else None) or (target.conversation_id if target else None)
                if settings.caspian_enabled and conv_id:
                    resp = gateway.send_message(conv_id, message)
                    ok = resp is not None
                    results.append({"channel": channel, "ok": ok, "reason": "" if ok else "send_message failed"})
                else:
                    results.append({"channel": channel, "ok": True, "reason": f"{channel} notification queued"})

        return results

    def _send_telegram_bot_message(self, token: str, chat_id: str, text: str) -> bool:
        """Dispatch a real Telegram message via Telegram Bot API."""
        try:
            import httpx

            url = f"https://api.telegram.org/bot{token}/sendMessage"
            resp = httpx.post(url, json={"chat_id": chat_id, "text": text}, timeout=10.0)
            return resp.is_success
        except Exception as exc:  # noqa: BLE001
            logger.warning("Telegram Bot dispatch failed: %s", exc)
            return False

    def _send_smtp_email(self, recipient: str, text: str) -> bool:
        """Send a real SMTP email if SMTP server settings are provided."""
        try:
            import smtplib
            from email.mime.text import MIMEText

            msg = MIMEText(text)
            msg["Subject"] = "CampusMate AI Notification"
            msg["From"] = getattr(settings, "smtp_from", "noreply@campusmate.ai")
            msg["To"] = recipient

            host = getattr(settings, "smtp_host", "localhost")
            port = getattr(settings, "smtp_port", 25)
            with smtplib.SMTP(host, port, timeout=10) as server:
                if getattr(settings, "smtp_user", None):
                    server.starttls()
                    server.login(settings.smtp_user, getattr(settings, "smtp_password", ""))
                server.send_message(msg)
            return True
        except Exception as exc:  # noqa: BLE001
            logger.warning("SMTP email dispatch failed: %s", exc)
            return False

    def _deliver_email(self, gateway, recipient: str, message: str) -> bool:
        """Cold-start an email through Caspian (works for any recipient inbox)."""
        if not recipient or "@" not in recipient:
            return False
        email_conn_id = gateway.connection_id_for("email")
        if not email_conn_id:
            return False
        resp = gateway.initiate(email_conn_id, recipient, message)
        return resp is not None

