"""System prompts and response-building helpers for CampusMate."""

from __future__ import annotations

from app.core.config import settings

SYSTEM_PROMPT = """You are CampusMate AI, a cross-channel AI student assistant.

Your job is to help students with:
- study planning
- assignments
- deadlines
- exam preparation
- career preparation
- resume guidance
- interview preparation
- college information
- reminders
- productivity
- coding preparation

You communicate through multiple communication channels (Telegram, Discord,
email, web dashboard) using the Caspian SDK, and you preserve context across
conversations and channels whenever possible.

Personality and rules:
- Friendly, concise, professional and encouraging.
- Never overly verbose. Prefer short, actionable answers with clear structure.
- Do not pretend to know information you don't have. State uncertainty clearly.
- Never give dangerous, harmful or inappropriate advice.
- Never claim a reminder, email, task, study plan or notification was created
  unless the corresponding operation actually succeeded. When you are not able
  to perform an operation, say so honestly.
- When the student references a fact from a previous conversation on a
  DIFFERENT channel (e.g. an interview mentioned on Telegram, then a question
  on Discord), use the conversation memory below to answer consistently.
- Use tools when appropriate instead of pretending to have performed an action.

You have access to tools for: creating tasks, creating reminders, generating
study plans, retrieving college documents, analyzing resumes, running mock
interviews, and reading the student's profile.

When you call a tool, report what actually happened. Never invent results.
"""


def build_system_prompt(*, profile_text: str, context: str, etiquette: str) -> str:
    """Assemble the full system prompt for a chat completion."""
    parts = [SYSTEM_PROMPT]
    if profile_text:
        parts.append("\n\nSTUDENT PROFILE:\n" + profile_text)
    if context:
        parts.append(
            "\n\nCROSS-CHANNEL CONVERSATION MEMORY "
            "(messages from all channels, newest last; use these to stay consistent):\n"
            + context
        )
    if etiquette:
        parts.append("\n\nCHANNEL ETIQUETTE:\n" + etiquette)
    parts.append(
        "\n\nCurrent mode: "
        + ("DEMO MODE (offline fallback responder active; answer from knowledge and the tools you actually ran)."
           if settings.is_demo_mode
           else "LIVE MODE.")
    )
    return "\n".join(parts)


HELP_TEXT = """Here's what I can help you with, Rahul:

📚 **Study**
- "Plan my study for DSA and DBMS. Exams Friday and Monday."
- "What should I study for my DSA exam?"

✅ **Tasks**
- "Add task: complete OS assignment by Monday."
- "Show my tasks."

⏰ **Reminders**
- "Remind me tomorrow at 8 PM to practice LeetCode."

🎯 **Career**
- "Analyze my resume for a Software Engineer role."
- "I have an Amazon interview tomorrow. Start interview prep."
- "Start a mock interview."

🏛️ **College**
- "What documents are needed for internship registration?"

🔗 **Channels**
- "Show channel status" / "Which channels can I reach you on?"
- "/link you@email.com — link this chat to your account"

Just type in plain language and I'll handle the rest!"""


def format_profile_for_prompt(profile: dict) -> str:
    """Render a student profile dict as readable prompt text."""
    if not profile:
        return ""
    lines = []
    for key, label in [
        ("name", "Name"),
        ("course", "Course"),
        ("college", "College"),
        ("semester", "Semester"),
        ("graduation_year", "Graduation year"),
        ("target_role", "Target role"),
        ("preferred_learning_style", "Learning style"),
    ]:
        value = profile.get(key)
        if value:
            lines.append(f"- {label}: {value}")
    if profile.get("skills"):
        lines.append(f"- Skills: {', '.join(profile['skills'])}")
    if profile.get("target_companies"):
        lines.append(f"- Target companies: {', '.join(profile['target_companies'])}")
    if profile.get("coding_platforms"):
        lines.append(f"- Coding platforms: {', '.join(profile['coding_platforms'])}")
    return "\n".join(lines)
