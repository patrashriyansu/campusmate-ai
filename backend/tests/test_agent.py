"""Agent tests: intent detection, tools, memory and cross-channel context."""

from __future__ import annotations

from app.agent.agent import CampusMateAgent
from app.agent.intents import Intent, detect_intent
from app.core.config import settings
from app.models import Task


def _agent(db, user_id):
    from app.models import User
    from app.services.user_service import get_or_create_profile

    user = db.query(User).filter(User.id == user_id).first()
    get_or_create_profile(db, user_id)
    return CampusMateAgent(db, user)


# ---------------------------------------------------------------------------
# Intent detection
# ---------------------------------------------------------------------------


def test_intent_detection():
    assert detect_intent("I have my DSA exam Friday. What should I study today?") == Intent.EXAM_PREPARATION
    assert detect_intent("Remind me tomorrow at 8 PM to practice trees") == Intent.REMINDER
    assert detect_intent("Add task: complete DBMS assignment by Tuesday") == Intent.ASSIGNMENT
    assert detect_intent("Review my resume") == Intent.RESUME
    assert detect_intent("What documents are needed for internship registration?") == Intent.DOCUMENT_QUERY
    assert detect_intent("Plan my study for DSA and DBMS") == Intent.STUDY_PLAN
    assert detect_intent("I have an Amazon interview tomorrow") == Intent.INTERVIEW
    assert detect_intent("What can you do?") == Intent.HELP
    assert detect_intent("hello there") == Intent.GREETING
    assert detect_intent("blah blah random chatter") == Intent.GENERAL_CHAT


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------


def test_create_task_tool(db, auth_headers):
    headers, _ = auth_headers
    from app.api.deps import get_current_user  # noqa: F401

    import jwt

    from app.core.config import settings as s

    token = headers["Authorization"].split(" ")[1]
    payload = jwt.decode(token, s.jwt_secret, algorithms=[s.jwt_algorithm])
    agent = _agent(db, int(payload["sub"]))

    result = agent.handle_text("Add task: complete OS assignment by next Monday")
    assert result.tools_used == ["create_task"]
    assert "OS assignment" in result.reply
    task = db.query(Task).filter(Task.title == "OS assignment").first()
    assert task is not None
    assert task.due_date is not None


def test_create_reminder_tool(db, auth_headers):
    headers, _ = auth_headers
    import jwt

    from app.core.config import settings as s

    token = headers["Authorization"].split(" ")[1]
    payload = jwt.decode(token, s.jwt_secret, algorithms=[s.jwt_algorithm])
    agent = _agent(db, int(payload["sub"]))

    result = agent.handle_text("Remind me tomorrow at 8 PM to practice LeetCode")
    assert result.intent == Intent.REMINDER.value
    assert result.tools_used == ["create_reminder"]
    assert "Reminder set" in result.reply


def test_study_plan_tool(db, auth_headers):
    headers, _ = auth_headers
    import jwt

    from app.core.config import settings as s

    token = headers["Authorization"].split(" ")[1]
    payload = jwt.decode(token, s.jwt_secret, algorithms=[s.jwt_algorithm])
    agent = _agent(db, int(payload["sub"]))

    result = agent.handle_text("Plan my study for DSA on Friday and DBMS next Monday, 3 hours daily")
    assert result.tools_used == ["create_study_plan"]
    assert "study plan" in result.reply.lower()


def test_greeting_reply(db, auth_headers):
    headers, _ = auth_headers
    import jwt

    from app.core.config import settings as s

    token = headers["Authorization"].split(" ")[1]
    payload = jwt.decode(token, s.jwt_secret, algorithms=[s.jwt_algorithm])
    agent = _agent(db, int(payload["sub"]))

    result = agent.handle_text("Hi!", channel="telegram", external_conversation_id="tg:1")
    assert "CampusMate" in result.reply


# ---------------------------------------------------------------------------
# Cross-channel memory
# ---------------------------------------------------------------------------


def test_cross_channel_context(db, auth_headers):
    """A fact stated on Telegram must be used when the user asks on Discord."""
    headers, _ = auth_headers
    import jwt

    from app.core.config import settings as s

    token = headers["Authorization"].split(" ")[1]
    payload = jwt.decode(token, s.jwt_secret, algorithms=[s.jwt_algorithm])
    agent = _agent(db, int(payload["sub"]))

    agent.handle_text(
        "I have an Amazon interview tomorrow",
        channel="telegram",
        external_conversation_id="tg:ctx-1",
    )
    result = agent.handle_text(
        "What should I practice tonight?",
        channel="discord",
        external_conversation_id="dc:ctx-1",
    )
    assert "Amazon" in result.reply, result.reply


def test_memory_is_cross_channel(db, auth_headers):
    headers, _ = auth_headers
    import jwt

    from app.agent.memory import ConversationMemory
    from app.core.config import settings as s

    token = headers["Authorization"].split(" ")[1]
    payload = jwt.decode(token, s.jwt_secret, algorithms=[s.jwt_algorithm])
    agent = _agent(db, int(payload["sub"]))

    agent.handle_text("My DBMS exam is next Friday", channel="telegram", external_conversation_id="tg:m1")
    agent.handle_text("I also have a math quiz", channel="email", external_conversation_id="em:m1")

    memory = ConversationMemory(db)
    context = memory.build_context(int(payload["sub"]))
    assert "DBMS" in context
    assert "math quiz" in context
