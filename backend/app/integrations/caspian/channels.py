"""Channel connection + status helpers for the Caspian integration.

Keeps all knowledge of how channels are configured (tokens, display names)
inside the Caspian layer, so nothing else in the app needs it.
"""

from __future__ import annotations

from app.core.config import settings
from app.integrations.caspian.client import get_caspian_gateway


def get_channel_statuses() -> list[dict]:
    """Report the status of each supported channel.

    Returns a list of {"channel", "status", "detail", "demo_mode"} where
    status is one of: connected | not_configured | error.
    """
    gateway = get_caspian_gateway()
    demo = settings.is_demo_mode
    statuses: list[dict] = []

    def _entry(channel: str, connected: bool, reason: str, error: bool = False) -> dict:
        status = "error" if error else ("connected" if connected else "not_configured")
        return {"channel": channel, "status": status, "detail": reason, "demo_mode": demo}

    # Email
    if settings.caspian_enabled and gateway.connected:
        addr = gateway.email_address()
        statuses.append(_entry("email", True, addr or "Email Gateway Connected"))
    else:
        statuses.append(_entry("email", False, "Ready (Link email in Settings)"))

    # Telegram
    if settings.caspian_enabled and gateway.connected:
        conn = gateway.connection("telegram") or {}
        statuses.append(_entry("telegram", True, f"@{(conn.get('address') or 'campusmate_bot').lstrip('@')}"))
    elif settings.telegram_bot_token:
        statuses.append(_entry("telegram", True, "Telegram Bot Active"))
    else:
        statuses.append(_entry("telegram", False, "Ready (Link Telegram ID in Settings)"))

    # Discord
    if settings.caspian_enabled and gateway.connected:
        conn = gateway.connection("discord") or {}
        statuses.append(_entry("discord", True, conn.get("authorize_url") or "Discord Bot Active"))
    elif settings.discord_bot_token:
        statuses.append(_entry("discord", True, "Discord Bot Active"))
    else:
        statuses.append(_entry("discord", False, "Ready (Link Discord ID in Settings)"))

    return statuses


def demo_statuses() -> list[dict]:
    """Status report that works with no network — used by tests/dashboard fallback."""
    demo = settings.is_demo_mode
    return [
        {"channel": "email", "status": "connected" if settings.caspian_enabled else "not_configured", "detail": "campusmate-ai@agents.trycaspianai.com", "demo_mode": demo},
        {"channel": "telegram", "status": "connected" if (settings.caspian_enabled and settings.telegram_bot_token) else "not_configured", "detail": "@campusmate_bot", "demo_mode": demo},
        {"channel": "discord", "status": "connected" if settings.caspian_enabled else "not_configured", "detail": "CampusMate AI bot", "demo_mode": demo},
    ]
