"""Tool implementations for the CampusMate agent.

Every tool performs a REAL operation and returns a ToolResult with the
outcome. No tool fakes success. Natural-language extraction is deterministic
and offline-safe; the LLM is only used for conversational replies.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime, timezone, timedelta

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import User
from app.services import (
    interview_service,
    reminder_service,
    resume_service,
    study_service,
    task_service,
)
from app.services.user_service import profile_to_dict
from app.utils.date_parser import parse_datetime
from app.utils.helpers import strip_leading_articles

_PRIORITY_HINT = {"high": re.compile(r"\b(urgent|important|high priority|asap|today)\b", re.I),
                  "low": re.compile(r"\b(low priority|whenever|someday|if free)\b", re.I)}

_WEEKDAY = re.compile(
    r"\b(this |next |coming )?(monday|tuesday|wednesday|thursday|friday|saturday|sunday|mon|tue|tues|wed|thu|thur|thurs|fri|sat|sun)\b",
    re.I,
)

_STOPWORDS = {"i", "i'll", "have", "my", "the", "a", "an", "on", "at", "is", "me", "to", "by", "for", "and", "exam", "test", "please", "pls"}


@dataclass
class AgentContext:
    """Everything a tool needs about the current student + thread."""

    db: Session
    user: User
    channel: str
    external_conversation_id: str | None
    profile: dict = field(default_factory=dict)
    external_id: str | None = None


@dataclass
class ToolResult:
    text: str
    action: str = ""
    success: bool = True
    data: dict = field(default_factory=dict)


def _infer_priority(text: str) -> str:
    if _PRIORITY_HINT["high"].search(text):
        return "high"
    if _PRIORITY_HINT["low"].search(text):
        return "low"
    return "medium"


def _parse_task(text: str) -> tuple[str, date | None, str]:
    """Extract title, due date and priority from natural-language task text."""
    cleaned = text
    cleaned = re.sub(
        r"\b(?:add|create|set|new)\s+task\b\s*[:,-]*\s*", "", cleaned, flags=re.I
    )
    cleaned = re.sub(
        r"^(?:please|pls|can you|could you|i want to|i need to|hey|hi)\s+",
        "", cleaned, flags=re.I,
    )
    cleaned = re.sub(
        r"^(?:add|create|set|new|finish|complete|submit|do)\s+", "", cleaned, flags=re.I
    )
    cleaned = cleaned.strip(" :,.-")

    priority = _infer_priority(cleaned)
    due_date: date | None = None
    dt = parse_datetime(cleaned)
    if dt and re.search(r"\b(tomorrow|tonight|next|monday|tuesday|wednesday|thursday|friday|saturday|sunday|in \d+ days|today|by|due|at \d)", cleaned, re.I):
        due_date = dt.date()

    title = re.sub(r"\b(by|before|at|on)\s+(this |next |coming )?(monday|tuesday|wednesday|thursday|friday|saturday|sunday|today|tomorrow|tonight|\d{1,2}(:\d{2})?\s*(am|pm)?|\d+)\b", "", cleaned, flags=re.I)
    title = re.sub(r"\b(this |next |coming )?(monday|tuesday|wednesday|thursday|friday|saturday|sunday|today|tomorrow|tonight|in \d+ (day|days|week|weeks))\b", "", title, flags=re.I)
    title = re.sub(r"\b(due|deadline)\s*:?\s*$", "", title, flags=re.I).strip(" .,:;-")
    title = strip_leading_articles(title)
    if len(title) < 2:
        title = cleaned
    return title or cleaned, due_date, priority


def _parse_reminder(text: str) -> tuple[str, datetime, str]:
    """Extract message, schedule and channel from 'remind me ...' text."""
    cleaned = re.sub(r"^(please|pls|can you|could you|hey|hi|yo)\s+", "", text, flags=re.I)
    cleaned = re.sub(r"\b(remind me|remind|set a reminder for me|set reminder|set a reminder|create a reminder)\b", "", cleaned, flags=re.I)
    cleaned = cleaned.strip(" .:,-")

    scheduled_at = parse_datetime(cleaned)
    if scheduled_at is None:
        scheduled_at = datetime.now().astimezone() + timedelta(hours=1)

    # Prefer an explicit channel request, default to the current channel.
    channel = "telegram"
    low = cleaned.lower()
    if re.search(r"\b(on|via|over|through)?\s*(discord)\b", low):
        channel = "discord"
    elif re.search(r"\b(on|via|over|through)?\s*(e-?mail|email)\b", low):
        channel = "email"
    elif re.search(r"\b(on|via|over|through)?\s*(telegram)\b", low):
        channel = "telegram"

    message = re.sub(r"\b(to|and|then)?\s*(on|via|over|through)?\s*(discord|telegram|email|e-mail)\b", "", cleaned, flags=re.I)
    message = re.sub(r"\b(in|within)\s+\d+\s+(day|days|hour|hours|minute|minutes|week|weeks)\b", "", message, flags=re.I)
    message = re.sub(r"\b(this |next |coming )?(monday|tuesday|wednesday|thursday|friday|saturday|sunday|today|tomorrow|tonight)\b", "", message, flags=re.I)
    message = re.sub(r"\b(at|by|before|on)\s+\d{1,2}(:\d{2})?\s*(am|pm)?\b", "", message, flags=re.I)
    message = re.sub(r"\b\d{1,2}(:\d{2})?\s*(am|pm)\b", "", message, flags=re.I)
    message = re.sub(r"\s{2,}", " ", message)
    message = strip_leading_articles(message.strip(" .:,-"))
    if len(message) < 2:
        message = cleaned
    return message[:200] or text[:200], scheduled_at, channel


def _parse_study_plan(text: str) -> tuple[list[str], dict[str, date], float]:
    """Extract subjects, exam dates and daily hours from a study-plan message."""
    today = date.today()
    exam_dates: dict[str, date] = {}
    subjects: set[str] = set()

    # "X exam on <weekday>" / "X on <weekday>" / "exam on <weekday>"
    for m in _WEEKDAY.finditer(text):
        day_word = m.group(2)
        day_idx = {"monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
                   "friday": 4, "saturday": 5, "sunday": 6}.get(day_word[:3])
        if day_idx is None:
            continue
        offset = (day_idx - today.weekday()) % 7 or 7
        target = today + timedelta(days=offset)

        before = text[: m.start()].strip()
        if before:
            phrase = re.split(r"[.,;:!?]|\band\b", before)[-1]
            subject = _clean_subject(phrase)
            if subject:
                subjects.add(subject)
                exam_dates[subject] = target

    # "my <subject> exam" pattern fallback.
    for m in re.finditer(r"\b([a-z0-9 ]{1,40}?)\s+exam\b", text, re.I):
        subject = _clean_subject(m.group(1))
        if subject:
            subjects.add(subject)

    daily_hours = 3.0
    hm = re.search(r"\b(\d+(?:\.\d+)?)\s*(hours?|hrs?)\s*(?:per\s*day|daily|a\s*day|each\s*day)?\b", text, re.I)
    if hm:
        daily_hours = float(hm.group(1))
    return list(subjects) or ["DSA"], exam_dates, daily_hours


def _clean_subject(phrase: str) -> str:
    words = phrase.split()
    keep = []
    for w in words:
        lw = re.sub(r"\W", "", w.lower())
        if not lw or lw in _STOPWORDS or lw in ("on", "for", "with", "to", "at"):
            continue
        keep.append(w)
    cleaned = " ".join(keep)
    cleaned = re.sub(r"^(i|im|i'?m|have|having)\b", "", cleaned, flags=re.I).strip()
    if len(cleaned) > 24:
        cleaned = cleaned[:24]
    return cleaned


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------


def tool_create_task(ctx: AgentContext, text: str) -> ToolResult:
    title, due_date, priority = _parse_task(text)
    task = task_service.create_task(
        ctx.db,
        user_id=ctx.user.id,
        title=title,
        due_date=due_date,
        priority=priority,
        source_channel=ctx.channel,
    )
    due = due_date.isoformat() if due_date else "no due date"
    return ToolResult(
        text=f"Task created: **{task.title}** (priority: {priority}, due: {due})",
        action="create_task",
        data={"task_id": task.id, "title": task.title, "due_date": due, "priority": priority},
    )


def tool_list_tasks(ctx: AgentContext) -> ToolResult:
    tasks = task_service.list_tasks(ctx.db, ctx.user.id, status="todo")
    if not tasks:
        return ToolResult(text="You have no open tasks. Want me to add one?", action="list_tasks", success=False)
    lines = ["Here are your open tasks:"]
    for t in tasks[:8]:
        due = f" (due {t.due_date.isoformat()})" if t.due_date else ""
        lines.append(f"- [ ] **{t.title}**{due} · {t.priority}")
    return ToolResult(text="\n".join(lines), action="list_tasks", data={"count": len(tasks)})


def tool_create_reminder(ctx: AgentContext, text: str) -> ToolResult:
    message, scheduled_at, channel = _parse_reminder(text)
    reminder = reminder_service.create_reminder(
        ctx.db,
        user_id=ctx.user.id,
        message=message,
        scheduled_at=scheduled_at,
        channel=channel,
        priority=_infer_priority(text),
        conversation_id=ctx.external_conversation_id,
    )
    when = scheduled_at.strftime("%A, %b %d at %I:%M %p")
    return ToolResult(
        text=f"Reminder set for **{when}** on **{channel}**: {message}",
        action="create_reminder",
        data={"reminder_id": reminder.id, "scheduled_at": scheduled_at.isoformat(), "channel": channel},
    )


def tool_create_study_plan(ctx: AgentContext, text: str) -> ToolResult:
    subjects, exam_dates, daily_hours = _parse_study_plan(text)
    plan = study_service.create_study_plan(
        ctx.db,
        user_id=ctx.user.id,
        subjects=subjects,
        exam_dates=exam_dates,
        daily_hours=daily_hours,
        goal=text[:300],
    )
    days = plan.plan.get("days", [])
    preview = "\n".join(
        f"  Day {d['day']} ({d['date']}): " + ", ".join(f"{s['subject']} → {s['topic']} ({s['hours']}h)" for s in d["sessions"])
        for d in days[:4]
    )
    subjects_label = ", ".join(subjects)
    return ToolResult(
        text=(
            f"Here's your **{len(days)}-day study plan** for {subjects_label} "
            f"({daily_hours:g}h/day):\n{preview}\n"
            f"{'...' if len(days) > 4 else ''}\nSaved to your dashboard. Ask me "
            f"'show my study plan' anytime to review it."
        ),
        action="create_study_plan",
        data={"plan_id": plan.id, "days": len(days), "subjects": subjects},
    )


def tool_rag_query(ctx: AgentContext, query: str) -> ToolResult:
    from app.rag.retriever import format_sources, retrieve

    results = retrieve(ctx.db, query, top_k=4)
    if not results:
        return ToolResult(
            text="I couldn't find that information in the available college documents. Ask the placement cell or admin for details.",
            action="rag_query",
            success=False,
            data={"sources": []},
        )
    sources = format_sources(results)
    doc_names = ", ".join(f"{s['title']}" for s in sources)
    excerpts = "\n\n".join(f"> {r['content'][:220]}..." for r in results[:2])
    return ToolResult(
        text=f"According to the college knowledge base ({doc_names}):\n{excerpts}",
        action="rag_query",
        data={"sources": sources},
    )


def tool_analyze_resume(ctx: AgentContext, target_role: str = "") -> ToolResult:
    resume = resume_service.latest_resume(ctx.db, ctx.user.id)
    role = target_role or (ctx.profile.get("target_role") or "Software Engineer")
    if resume is None:
        return ToolResult(
            text="I don't have your resume yet. Upload it in the Resume Analyzer on the dashboard (or via a supported channel), then ask me to analyze it.",
            action="analyze_resume",
            success=False,
        )
    analysis = resume.analysis
    lines = [
        f"**ATS Score: {analysis.get('ats_score', resume.ats_score)}/100**",
        "",
        analysis.get("summary", resume.summary),
        "",
        f"Detected skills: {', '.join(resume.skills[:10]) or 'none'}",
    ]
    if resume.missing_skills:
        lines.append(f"Missing for {analysis.get('target_role','this role')}: {', '.join(resume.missing_skills[:8])}")
    lines.append("")
    lines.extend(f"- {s}" for s in analysis.get("suggestions", [])[:4])
    return ToolResult(
        text="\n".join(lines),
        action="analyze_resume",
        data={"ats_score": resume.ats_score, "skills": resume.skills, "missing": resume.missing_skills},
    )


def tool_start_interview(ctx: AgentContext, text: str) -> ToolResult:
    company, role, experience = _extract_interview_details(text, ctx.profile)
    session = interview_service.start_session(
        ctx.db, user_id=ctx.user.id, company=company, role=role, experience_level=experience
    )
    first_q = session.questions[0] if session.questions else None
    return ToolResult(
        text=(
            f"Mock interview started for **{company or 'target company'}** · **{role or 'Software Engineering'}**.\n"
            f"Your preparation focus: {', '.join(session.topic_plan.get('technical_topics', []))}.\n\n"
            f"**Question 1:** {first_q}"
        ),
        action="start_interview",
        data={"session_id": session.id, "company": company, "question": first_q},
    )


def tool_mock_interview_answer(ctx: AgentContext, answer: str) -> ToolResult:
    session = interview_service.latest_active_session(ctx.db, ctx.user.id)
    if session is None:
        return ToolResult(
            text="You don't have an active mock interview. Say 'start a mock interview' to begin one.",
            action="mock_interview_answer",
            success=False,
        )
    result = interview_service.evaluate_answer(ctx.db, session, answer)
    lines = [
        f"Score: **{result['score']}/100**",
        f"Feedback: {result['feedback']}",
        f"Improvement: {result['improvement']}",
    ]
    if result["next_question"]:
        lines.append(f"\n**Question {result['question_index'] + 2}:** {result['next_question']}")
    else:
        lines.append("\n🎉 That was your last question — interview complete! Great work.")
    return ToolResult(
        text="\n".join(lines),
        action="mock_interview_answer",
        data={"score": result["score"], "next_question": result["next_question"]},
    )


def _extract_interview_details(text: str, profile: dict) -> tuple[str, str, str]:
    company = ""
    # "an Amazon interview", "Amazon interview tomorrow" (word directly before "interview")
    m = re.search(r"\b(?:an?\s+)?([A-Z][A-Za-z0-9&]{1,24}?)\s+interview\b", text)
    if m:
        company = m.group(1).strip()
    if not company:
        # "interview at Google" / "interview for Google tomorrow"
        m = re.search(r"\b(?:at|for|with)\s+([A-Z][A-Za-z0-9&\s]{1,24}?)\s+(?:interview|role|tomorrow|next|today)", text)
        if m:
            company = m.group(1).strip()
    if not company:
        # "preparing for Google"
        m = re.search(r"\b(?:at|for|with)\s+([A-Z][A-Za-z0-9&\s]{1,24}?)$", text)
        if m:
            company = m.group(1).strip()

    role = ""
    m = re.search(r"\b(software|frontend|backend|full.?stack|data|ml|devops|sde|product|manager)\b[^.,]*(?:engineer|developer|scientist|analyst|intern)", text, re.I)
    if m:
        role = m.group(0).strip()[:60]

    experience = "fresher"
    for key in ("fresher", "intern", "entry", "junior", "mid", "senior", "experienced"):
        if re.search(rf"\b{key}\b", text, re.I):
            experience = key
            break

    if not company and profile.get("target_companies"):
        company = profile["target_companies"][0]
    if not role and profile.get("target_role"):
        role = profile["target_role"]
    return company, role, experience


def tool_profile(ctx: AgentContext) -> ToolResult:
    profile = ctx.profile
    if not profile.get("name") and not profile.get("course"):
        return ToolResult(
            text="I don't have your profile set up yet. Update it in Settings on the dashboard, or tell me e.g. 'my name is Rahul, B.Tech CSE, 4th semester, targeting Software Engineer'.",
            action="get_profile",
            success=False,
        )
    lines = ["Your profile:"]
    for key, label in [("name", "Name"), ("course", "Course"), ("college", "College"),
                       ("semester", "Semester"), ("graduation_year", "Graduation"),
                       ("target_role", "Target role")]:
        if profile.get(key):
            lines.append(f"- {label}: {profile[key]}")
    if profile.get("skills"):
        lines.append(f"- Skills: {', '.join(profile['skills'])}")
    return ToolResult(text="\n".join(lines), action="get_profile", data=profile)


def tool_dashboard_summary(ctx: AgentContext) -> ToolResult:
    open_tasks = task_service.list_tasks(ctx.db, ctx.user.id, status="todo")
    reminders = reminder_service.list_reminders(ctx.db, ctx.user.id)
    now = datetime.now(timezone.utc)
    upcoming = [r for r in reminders if r.scheduled_at > now and r.status == "scheduled"][:3]
    lines = []
    name = ctx.profile.get("name") or ctx.user.full_name or "there"
    lines.append(f"Here's your overview, {name}:")
    if open_tasks:
        lines.append(f"\nOpen tasks ({len(open_tasks)}):")
        for t in open_tasks[:3]:
            due = f" due {t.due_date.isoformat()}" if t.due_date else ""
            lines.append(f"- {t.title}{due}")
    if upcoming:
        lines.append("\nUpcoming reminders:")
        for r in upcoming:
            lines.append(f"- {r.message} → {r.scheduled_at.strftime('%b %d %I:%M %p')} ({r.channel})")
    if not open_tasks and not upcoming:
        lines.append("\nNothing pending. Add a task or reminder anytime.")
    lines.append("\nTip: open the dashboard to see your study plan and analytics.")
    return ToolResult(text="\n".join(lines), action="dashboard_summary")


def tool_smart_reach(ctx: AgentContext, text: str) -> ToolResult:
    """Create a cross-channel notification and route it via NotificationService."""
    from app.integrations.notifications.service import NotificationService

    title = ""
    m = re.match(r"^(?:notify|alert|inform|ping|tell)\s+me\b", text, re.I)
    body = re.sub(r"^(?:notify|alert|inform|ping|tell)\s+me\b", "", text, flags=re.I).strip()
    if not body:
        body = text
    svc = NotificationService()
    result = svc.send_smart(ctx.db, user_id=ctx.user.id, message=body, title=title)
    return ToolResult(
        text=result["reply"],
        action="smart_reach",
        data={"notification_id": result.get("notification_id")},
    )
