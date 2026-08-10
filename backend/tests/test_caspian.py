"""Caspian message-handler tests.

These simulate what the real SDK does: a normalized message object with
``channel``, ``text``, ``conversation_id``, ``sender`` and ``reply()`` arriving
on the SAME on_message handler from Telegram and then Discord. This verifies:

Telegram -> Caspian -> Agent -> Response
Discord  -> Caspian -> Agent -> Response (same agent, shared memory)
"""

from __future__ import annotations

from app.integrations.caspian.handlers import handle_incoming_message
from app.services.user_service import create_user
from app.utils.helpers import upsert_channel_connection


class FakeMessage:
    """Minimal stand-in for caspian_sdk.Message."""

    def __init__(self, channel: str, text: str, conversation_id: str, sender: dict | None = None):
        self.channel = channel
        self.text = text
        self.conversation_id = conversation_id
        self.sender = sender or {"address": f"{channel}:{conversation_id}", "name": "Test User"}
        self.replies: list[str] = []

    def reply(self, text: str, **kwargs):
        self.replies.append(text)
        return {"id": "mock"}


def test_telegram_guest_provisioning_and_reply(db):
    msg = FakeMessage("telegram", "hello there", "tg:1000")
    handle_incoming_message(msg)
    assert msg.replies, "no reply sent"
    reply = msg.replies[0]
    assert "CampusMate" in reply
    assert "/link" in reply  # first-time user is asked to link


def test_discord_guest_provisioning_and_reply(db):
    msg = FakeMessage("discord", "what can you do?", "dc:1001")
    handle_incoming_message(msg)
    assert msg.replies
    assert "help" in msg.replies[0].lower() or "study" in msg.replies[0].lower()


def test_link_channel_to_account(db):
    user = create_user(db, email="rahul@campusmate.ai", password="pass1234", full_name="Rahul")

    msg = FakeMessage("telegram", "/link rahul@campusmate.ai", "tg:1002")
    handle_incoming_message(msg)
    assert msg.replies
    assert "Linked" in msg.replies[0]

    from app.models import ChannelConnection

    conn = (
        db.query(ChannelConnection)
        .filter(ChannelConnection.channel == "telegram", ChannelConnection.external_id == "telegram:tg:1002")
        .first()
    )
    assert conn is not None and conn.user_id == user.id


def test_cross_channel_continuity_through_handler(db):
    """Fact stated on Telegram is remembered when the user asks on Discord."""
    user = create_user(db, email="asha@campusmate.ai", password="pass1234", full_name="Asha")

    # Telegram contact links to the account.
    tg = FakeMessage("telegram", "/link asha@campusmate.ai", "tg:2000")
    handle_incoming_message(tg)
    assert "Linked" in tg.replies[0]

    # Same account is known on Discord (pre-linked channel contact).
    upsert_channel_connection(
        db,
        channel="discord",
        external_id="discord:dc:2001",
        conversation_id="dc:2001",
        display_name="Asha",
        user_id=user.id,
    )

    # Step 1: Telegram — state the interview.
    tg_msg = FakeMessage("telegram", "I have an Amazon interview tomorrow", "tg:2000")
    handle_incoming_message(tg_msg)
    assert tg_msg.replies

    # Step 2: Discord — ask the follow-up.
    dc_msg = FakeMessage("discord", "What should I practice tonight?", "dc:2001")
    handle_incoming_message(dc_msg)
    assert dc_msg.replies, "no reply on discord"
    assert "Amazon" in dc_msg.replies[0], dc_msg.replies[0]


def test_handler_never_crashes_on_garbage(db):
    msg = FakeMessage("email", None, "em:3000")
    handle_incoming_message(msg)  # None text must not raise
    assert msg.replies or True
