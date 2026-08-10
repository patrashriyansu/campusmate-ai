"""Caspian gateway wrapper — the ONLY place the CommClient is constructed.

Responsibilities:
- build one CommClient (reads CASPIAN_API_KEY / CASPIAN_BASE_URL)
- connect configured channels (email / telegram / discord)
- register the single on_message handler
- run the blocking listener in a daemon thread
- expose proactive send helpers for Smart Reach and reminders
"""

from __future__ import annotations

import logging
import threading

from app.core.config import settings

logger = logging.getLogger(__name__)


class CaspianGateway:
    """Owns the CommClient lifecycle and channel connections."""

    def __init__(self) -> None:
        self._client = None
        self._connections: dict[str, dict] = {}
        self._listener_thread: threading.Thread | None = None
        self._behavior_prompt: str = ""
        self._error: str = ""

    # ------------------------------------------------------------------ #
    # State
    # ------------------------------------------------------------------ #
    @property
    def configured(self) -> bool:
        return settings.caspian_enabled

    @property
    def connected(self) -> bool:
        return self._client is not None

    @property
    def last_error(self) -> str:
        return self._error

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #
    def connect(self, wait_for_provision: bool = True) -> bool:
        """Connect configured channels and start the listener.

        Returns True when at least one channel is connected. Never raises;
        connection problems are logged and surfaced via ``last_error``.
        """
        if not self.configured:
            self._error = "CASPIAN_API_KEY is not set."
            return False
        if self.connected:
            return True
        try:
            from caspian_sdk import CommClient

            self._client = CommClient(
                api_key=settings.caspian_api_key,
                base_url=settings.caspian_base_url,
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("Caspian CommClient init failed")
            self._client = None
            self._error = f"CommClient init failed: {exc}"
            return False

        try:
            self._connections["email"] = self._client.connect_email(
                username=settings.caspian_email_username
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Caspian email connect failed: %s", exc)

        if settings.telegram_bot_token:
            try:
                self._connections["telegram"] = self._client.connect_telegram(
                    bot_token=settings.telegram_bot_token
                )
            except Exception as exc:  # noqa: BLE001
                logger.warning("Caspian telegram connect failed: %s", exc)
                self._error = f"telegram: {exc}"

        if settings.discord_bot_token:
            try:
                self._connections["discord"] = self._client.connect_discord(
                    bot_token=settings.discord_bot_token
                )
            except Exception as exc:  # noqa: BLE001
                logger.warning("Caspian discord connect (BYO bot) failed: %s", exc)
                self._error = f"discord: {exc}"
        else:
            try:
                conn = self._client.install_discord(
                    display_name=settings.discord_bot_display_name
                )
                self._connections["discord"] = conn
                if conn.get("authorize_url"):
                    logger.info("Discord authorize URL: %s", conn["authorize_url"])
            except Exception as exc:  # noqa: BLE001
                logger.warning("Caspian discord install failed: %s", exc)
                self._error = f"discord: {exc}"

        if not self._connections:
            self._error = "No channels could be connected (check tokens in .env)."
            return False

        try:
            self._behavior_prompt = self._client.behavior_prompt()
        except Exception as exc:  # noqa: BLE001
            logger.warning("behavior_prompt unavailable: %s", exc)

        self._register_handler()
        self._start_listener()
        return True

    def _register_handler(self) -> None:
        from app.integrations.caspian.handlers import handle_incoming_message

        self._client.on_message(handle_incoming_message)

    def _start_listener(self) -> None:
        if self._listener_thread and self._listener_thread.is_alive():
            return
        self._listener_thread = threading.Thread(
            target=self._listen_loop,
            name="caspian-listener",
            daemon=True,
        )
        self._listener_thread.start()

    def _listen_loop(self) -> None:
        logger.info("Caspian listener starting on %s", settings.caspian_base_url)
        try:
            self._client.listen(ack="Got it — CampusMate is thinking…")
        except Exception as exc:  # noqa: BLE001
            logger.exception("Caspian listen loop crashed")
            self._error = f"listen loop: {exc}"

    # ------------------------------------------------------------------ #
    # Proactive sends (Smart Reach / reminders)
    # ------------------------------------------------------------------ #
    def send_message(self, conversation_id: str, text: str) -> dict | None:
        """Send into an existing conversation. Returns response or None."""
        if not self.connected or not conversation_id:
            return None
        try:
            return self._client.send_message(conversation_id, text=text)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Caspian send_message failed for %s: %s", conversation_id, exc)
            return None

    def initiate(self, connection_id: str, recipient: str, text: str) -> dict | None:
        """Cold-start a conversation (e.g. an email to a student's inbox)."""
        if not self.connected or not connection_id:
            return None
        try:
            return self._client.initiate(connection_id, recipient, text)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Caspian initiate failed for %s: %s", recipient, exc)
            return None

    def behavior_prompt_text(self) -> str:
        return self._behavior_prompt

    def connection(self, channel: str) -> dict | None:
        return self._connections.get(channel)

    def email_address(self) -> str | None:
        email = self._connections.get("email") or {}
        return email.get("address")

    def connection_id_for(self, channel: str) -> str | None:
        conn = self._connections.get(channel) or {}
        return conn.get("id")

    def close(self) -> None:
        if self._client is not None:
            try:
                self._client.close()
            except Exception:  # noqa: BLE001
                pass
        self._client = None


_instance: CaspianGateway | None = None


def get_caspian_gateway() -> CaspianGateway:
    global _instance
    if _instance is None:
        _instance = CaspianGateway()
    return _instance


def connect_caspian(wait_for_provision: bool = True) -> bool:
    """Idempotent startup helper: connect channels, start listener."""
    return get_caspian_gateway().connect(wait_for_provision=wait_for_provision)
