"""The CampusMate agent orchestrator.

One entry point — ``CampusMateAgent.handle_text`` — is used by BOTH the REST
chat API and the Caspian on_message handler. It:

1. resolves the student identity
2. detects intent
3. injects cross-channel memory (Telegram/Discord/email/dashboard)
4. calls the right tool(s) and reports real outcomes
5. falls back to an offline demo responder when no LLM is configured

The most important behaviour is cross-channel continuity: a fact stated on
Telegram (e.g. an interview tomorrow) is visible when the same student asks
on Discord.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from app.agent.intents import Intent, detect_intent
from app.agent.memory import ConversationMemory
from app.agent.prompts import HELP_TEXT, build_system_prompt, format_profile_for_prompt
from app.agent.tools import (
    AgentContext,
    ToolResult,
    tool_analyze_resume,
    tool_create_reminder,
    tool_create_study_plan,
    tool_create_task,
    tool_dashboard_summary,
    tool_list_tasks,
    tool_mock_interview_answer,
    tool_profile,
    tool_rag_query,
    tool_smart_reach,
    tool_start_interview,
)
from app.core.config import settings
from app.integrations.featherless.llm import get_llm_client
from app.models import User
from app.services.user_service import profile_to_dict
from app.utils.helpers import channel_display_name, record_event

logger = logging.getLogger(__name__)

_INTERVIEW_CONTEXT_RE = re.compile(
    r"(?P<company>[A-Z][A-Za-z0-9&]{1,30}?)\s+interview"
    r"|interview(?:\s+at|\s+with)?\s+(?P<company2>[A-Z][A-Za-z0-9&]{1,30}?)",
    re.I,
)
_TIME_WORD_RE = re.compile(r"\b(tomorrow|tonight|next|today|\d{1,2}(:\d{2})?\s*(am|pm)?)\b", re.I)


@dataclass
class AgentResult:
    reply: str
    intent: str
    tools_used: list[str] = field(default_factory=list)
    sources: list[dict] = field(default_factory=list)
    demo_mode: bool = True
    conversation_id: int | None = None


def _interview_focus_plan(company: str, role: str = "software engineering") -> str:
    return (
        f"For your **{company} interview** today/tomorrow, focus tonight on:\n"
        "1. Arrays and hashing\n"
        "2. Binary trees\n"
        "3. Two-pointer problems\n"
        "4. Behavioral questions (STAR method)\n"
        f"5. Walking through your projects clearly (for the {role} role)"
    )


def _find_pending_interview(context: str) -> str | None:
    """Try to surface interview context from cross-channel memory."""
    if not context or "interview" not in context.lower():
        return None
    match = _INTERVIEW_CONTEXT_RE.search(context)
    company = (match.group("company") or match.group("company2")) if match else "your"
    return _interview_focus_plan(company)


class CampusMateAgent:
    """Stateless orchestrator; persistence happens inside handle_text."""

    def __init__(self, db: Session, user: User) -> None:
        self.db = db
        self.user = user
        self.profile = profile_to_dict(getattr(user, "profile", None)) or {}
        if not self.profile:
            from app.services.user_service import get_or_create_profile

            self.profile = profile_to_dict(get_or_create_profile(db, user.id))

    # ------------------------------------------------------------------ #
    # Public entry point
    # ------------------------------------------------------------------ #
    def handle_text(
        self,
        text: str,
        *,
        channel: str = "dashboard",
        external_conversation_id: str | None = None,
        sender: dict | None = None,
        external_id: str | None = None,
    ) -> AgentResult:
        text = (text or "").strip()
        if not text:
            return AgentResult(reply="I didn't catch that. Can you rephrase?", intent=Intent.GENERAL_CHAT.value, demo_mode=settings.is_demo_mode)

        intent = detect_intent(text)
        memory = ConversationMemory(self.db)
        ctx = AgentContext(
            db=self.db,
            user=self.user,
            channel=channel,
            external_conversation_id=external_conversation_id or f"dashboard:{self.user.id}",
            profile=self.profile,
        )
        ctx.external_id = external_id
        self._last_ctx = ctx

        # Persist the user's message so cross-channel memory includes it.
        memory.store(
            user_id=self.user.id,
            channel=channel,
            external_conversation_id=ctx.external_conversation_id,
            role="user",
            content=text,
            intent=intent.value,
        )

        # Commands first.
        if intent in (Intent.LINK_ACCOUNT,):
            result = self._handle_link(text, sender)
        elif intent == Intent.CHANNELS:
            result = self._handle_channels()
        elif intent == Intent.HELP:
            result = ToolResult(text=HELP_TEXT, action="help")
        elif intent == Intent.MEMORY_REMEMBER:
            result = self._handle_memory_remember(text)
        elif intent == Intent.MEMORY_FORGET:
            result = self._handle_memory_forget(text)
        elif intent == Intent.MEMORY_SHOW:
            result = self._handle_memory_show()
        elif intent == Intent.REMINDER:
            result = tool_create_reminder(ctx, text)
        elif intent in (Intent.TASK_MANAGEMENT, Intent.ASSIGNMENT, Intent.DEADLINE):
            result = self._handle_tasks(ctx, text)
        elif intent in (Intent.STUDY_PLAN, Intent.CODING):
            result = self._handle_study(ctx, text)
        elif intent in (Intent.EXAM_PREPARATION, Intent.SCHEDULE):
            result = self._handle_exam(ctx, text)
        elif intent in (Intent.DOCUMENT_QUERY, Intent.COLLEGE_INFO):
            result = tool_rag_query(ctx, text)
        elif intent == Intent.RESUME:
            result = self._handle_resume(ctx, text)
        elif intent in (Intent.INTERVIEW, Intent.MOCK_INTERVIEW):
            result = self._handle_interview(ctx, text)
        elif intent in (Intent.CAREER, Intent.PROFILE):
            result = self._handle_career_profile(ctx, text)
        elif intent == Intent.SMART_REACH:
            result = tool_smart_reach(ctx, text)
        elif intent == Intent.DASHBOARD:
            result = tool_dashboard_summary(ctx)
        elif intent == Intent.THANKS:
            result = ToolResult(text="You're welcome! Anything else I can help with?", action="thanks")
        elif intent == Intent.CANCEL:
            result = ToolResult(text="Cancelled. Let me know what you'd like to do next.", action="cancel")
        elif intent in (Intent.GREETING, Intent.GENERAL_CHAT):
            result = self._handle_conversational(ctx, text, memory)
        else:
            result = self._handle_conversational(ctx, text, memory)

        reply = result.text
        if settings.is_demo_mode and not result.data.get("demo_label"):
            pass  # keep replies clean

        # Persist the assistant reply in the same thread.
        message, conversation = memory.store(
            user_id=self.user.id,
            channel=channel,
            external_conversation_id=ctx.external_conversation_id,
            role="assistant",
            content=reply,
            intent=intent.value,
        )

        record_event(self.db, "ai_request", user_id=self.user.id, channel=channel, payload={"intent": intent.value})

        return AgentResult(
            reply=reply,
            intent=intent.value,
            tools_used=[result.action] if result.action else [],
            sources=result.data.get("sources", []) if isinstance(result.data, dict) else [],
            demo_mode=settings.is_demo_mode,
            conversation_id=conversation.id,
        )

    # ------------------------------------------------------------------ #
    # Intent handlers
    # ------------------------------------------------------------------ #
    def _handle_link(self, text: str, sender: dict | None) -> ToolResult:
        m = re.search(r"/link\s+(\S+@\S+)", text)
        email = m.group(1).lower() if m else ""
        if not email:
            return ToolResult(
                text="To link this chat to your CampusMate account, reply with `/link your@email.com`.",
                action="link_account",
                success=False,
            )
        from app.models import User as UserModel
        from app.services.user_service import link_channel_to_user

        target = self.db.query(UserModel).filter(UserModel.email == email).first()
        if target is None:
            return ToolResult(
                text=f"No CampusMate account exists for {email}. Register first on the dashboard, then link again.",
                action="link_account",
                success=False,
            )
        external_id = getattr(self._last_ctx, "external_id", None) or f"{self._last_ctx.channel}:{self.user.id}"
        link_channel_to_user(
            self.db,
            user_id=target.id,
            channel=self._last_ctx.channel,
            external_id=external_id,
            conversation_id=self._last_ctx.external_conversation_id,
        )
        return ToolResult(
            text=f"Linked this chat to **{email}**. This conversation now shares context with your other channels.",
            action="link_account",
        )

    def _handle_channels(self) -> ToolResult:
        from app.integrations.caspian.channels import get_channel_statuses

        statuses = get_channel_statuses()
        lines = ["**One AI. Multiple channels.** Here's where you can reach me:"]
        for s in statuses:
            icon = {"telegram": "✈️", "discord": "🎮", "email": "✉️"}.get(s["channel"], "•")
            state = "CONNECTED" if s["status"] == "connected" else s["status"].replace("_", " ")
            lines.append(f"- {icon} **{channel_display_name(s['channel'])}**: {state}")
        if settings.is_demo_mode:
            lines.append("\n*(Demo mode: channels shown as connected when their credentials exist in .env)*")
        return ToolResult(text="\n".join(lines), action="channels", data={"statuses": statuses})

    def _handle_memory_remember(self, text: str) -> ToolResult:
        from app.services.memory_service import remember_user_fact

        mem = remember_user_fact(self.db, self.user.id, text)
        return ToolResult(
            text=f"✓ **Saved to AI Memory**: I'll remember that you {mem.value.lower()}.",
            action="remember_memory",
        )

    def _handle_memory_forget(self, text: str) -> ToolResult:
        from app.services.memory_service import forget_user_fact

        count = forget_user_fact(self.db, self.user.id, text)
        if count > 0:
            return ToolResult(
                text="✓ **Memory Updated**: I've removed that preference from your AI memory.",
                action="forget_memory",
            )
        return ToolResult(
            text="I couldn't find a matching memory to remove. Say \"show memory\" to list what I currently remember.",
            action="forget_memory",
            success=False,
        )

    def _handle_memory_show(self) -> ToolResult:
        from app.services.memory_service import list_user_memories

        mems = list_user_memories(self.db, self.user.id)
        if not mems:
            return ToolResult(
                text="Your AI memory is currently empty. You can tell me things like \"Remember that I prefer studying at night\".",
                action="show_memory",
            )
        lines = ["**Your Stored AI Memories:**"]
        for m in mems:
            lines.append(f"- **{m.key.replace('_', ' ').title()}**: {m.value}")
        return ToolResult(text="\n".join(lines), action="show_memory")

    def _handle_tasks(self, ctx: AgentContext, text: str) -> ToolResult:
        low = text.lower()
        if re.search(r"\b(show|list|my|what)\s+(tasks|to-do|todo|assignments)\b", low) or re.match(r"^(tasks|todo|to-do|assignments)$", low):
            return tool_list_tasks(ctx)
        return tool_create_task(ctx, text)

    def _handle_study(self, ctx: AgentContext, text: str) -> ToolResult:
        low = text.lower()
        if re.search(r"\b(show|view|what'?s|what is)\s+(my\s+)?(study plan|study schedule|plan)\b", low) or re.match(r"^(study plan|study schedule)$", low):
            from app.services.study_service import list_study_plans

            plans = list_study_plans(ctx.db, ctx.user.id)
            if not plans:
                return ToolResult(text="You don't have a study plan yet. Tell me your subjects and exam dates and I'll build one.", action="list_study_plans", success=False)
            p = plans[0]
            days = p.plan.get("days", [])
            preview = "\n".join(
                f"  Day {d['day']} ({d['date']}): " + ", ".join(f"{s['subject']} → {s['topic']} ({s['hours']}h)" for s in d["sessions"])
                for d in days[:4]
            )
            return ToolResult(text=f"Your study plan ({len(days)} days, {p.daily_hours:g}h/day):\n{preview}", action="list_study_plans")
        return tool_create_study_plan(ctx, text)

    def _handle_exam(self, ctx: AgentContext, text: str) -> ToolResult:
        low = text.lower()
        # Cross-channel: if an interview was mentioned earlier (other channel),
        # answer in that context — this is the core demo continuity.
        memory = ConversationMemory(self.db)
        context = memory.build_context(self.user.id, limit=8)
        plan = _find_pending_interview(context)
        if plan:
            return ToolResult(text=plan, action="exam_preparation")
        if "interview" in low:
            return ToolResult(text=_interview_focus_plan("your target company"), action="exam_preparation")
        # If subjects/dates present, build a plan; otherwise generic guidance.
        if re.search(r"\b(study|prepare|plan|syllabus|exam|test)\b", low) and re.search(r"\b(on|tonight|friday|monday|tuesday|wednesday|thursday|saturday|sunday|next|today|tomorrow|hour)\b", low):
            return tool_create_study_plan(ctx, text)
        return ToolResult(
            text="Great — let's prep for your exam. Tell me which subjects and when the exams are "
                 "(e.g. \"DSA on Friday, DBMS next Monday\") and I'll build your plan.",
            action="exam_preparation",
            success=False,
        )

    def _handle_resume(self, ctx: AgentContext, text: str) -> ToolResult:
        role = ""
        m = re.search(r"\bfor (?:a |an )?([\w\s&-]{3,40}?)\s*(?:role|job|position)?$", text, re.I)
        if m:
            role = m.group(1).strip()
        return tool_analyze_resume(ctx, target_role=role)

    def _handle_interview(self, ctx: AgentContext, text: str) -> ToolResult:
        low = text.lower()
        if re.search(r"\b(mock|practice|start|continue|next question|answer)\b", low) or "answer" in low:
            if "answer" in low or re.search(r"\b(continue|next)\b", low):
                return self._handle_mock_answer(ctx, text)
            return tool_start_interview(ctx, text)
        # Real interview coming up -> start prep + optionally schedule a reminder.
        result = tool_start_interview(ctx, text)
        company = result.data.get("company", "")
        return ToolResult(
            text=(
                f"{result.text}\n\nWould you like me to set a reminder for your {company} interview? "
                "Just say \"remind me tomorrow at 8 PM\"."
            ),
            action="interview_prep",
            data=result.data,
        )

    def _handle_mock_answer(self, ctx: AgentContext, text: str) -> ToolResult:
        answer = re.sub(r"^(my answer is|answer[: ]|the answer is)\s*", "", text, flags=re.I).strip()
        return tool_mock_interview_answer(ctx, answer)

    def _handle_career_profile(self, ctx: AgentContext, text: str) -> ToolResult:
        low = text.lower()
        if re.search(r"\b(career|role|job|company|target)\b", low) and re.search(r"\b(what|which|suggest|recommend|advice)\b", low):
            return self._career_advice(ctx)
        if re.search(r"\b(profile|update|set)\b", low):
            self._maybe_capture_profile(ctx, text)
            return tool_profile(ctx)
        return tool_profile(ctx)

    def _career_advice(self, ctx: AgentContext) -> ToolResult:
        target_role = ctx.profile.get("target_role") or "Software Engineer"
        skills = ctx.profile.get("skills") or []
        companies = ctx.profile.get("target_companies") or []
        lines = [
            f"Based on your profile, you're targeting **{target_role}**."
        ]
        if skills:
            lines.append(f"Your strongest signals: {', '.join(skills[:6])}.")
        if companies:
            lines.append(f"Target companies: {', '.join(companies)}.")
        lines.append("\nRecommended focus:")
        lines.append("1. Master core DSA (arrays, hashing, trees, DP)")
        lines.append("2. Build 2-3 strong projects with measurable impact")
        lines.append("3. Practice 1-2 mock interviews weekly")
        lines.append("4. Keep your resume ATS-optimized for the role")
        return ToolResult(text="\n".join(lines), action="career_advice")

    def _maybe_capture_profile(self, ctx: AgentContext, text: str) -> None:
        """Best-effort profile capture from free text, e.g.
        'my name is Rahul, B.Tech CSE 4th semester, targeting Software Engineer'."""
        from app.services.user_service import update_profile

        fields: dict = {}
        m = re.search(r"\bmy name is ([A-Za-z][A-Za-z '-]{1,60})", text, re.I)
        if m:
            fields["name"] = m.group(1).strip()
        m = re.search(r"\b(course|branch) is ([A-Za-z0-9 .\-]{1,60})", text, re.I)
        if m:
            fields["course"] = m.group(2).strip()
        m = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)? (semester|sem)\b", text, re.I)
        if m:
            fields["semester"] = int(m.group(1))
        m = re.search(r"\btargeting?\s+(?:a |an )?([A-Za-z ]{2,40}?)(?: role| engineer| developer)?\b", text, re.I)
        if m:
            fields["target_role"] = m.group(1).strip().title()
        m = re.search(r"\b(?:at|college|university)\s+([A-Z][A-Za-z .]{2,40})", text, re.I)
        if m:
            fields["college"] = m.group(1).strip()
        if fields:
            update_profile(self.db, self.user.id, fields)
            self.profile.update(fields)

    def _handle_conversational(self, ctx: AgentContext, text: str, memory: ConversationMemory) -> ToolResult:
        low = text.lower()
        context = memory.build_context(self.user.id, limit=8)

        # Only trigger cross-channel interview context if user explicitly asks what to study/prepare/do for interview
        if ("interview" in low or re.search(r"\b(what|how|prep|prepare)\b", low)) and "interview" in context.lower():
            plan = _find_pending_interview(context)
            if plan and not re.search(r"\b(more|give|expand|details|further)\b", low):
                return ToolResult(text=plan, action="cross_channel_context")

        if not settings.llm_enabled:
            return ToolResult(text=self._demo_reply(ctx, text, memory), action="demo_reply")

        profile_text = format_profile_for_prompt(self.profile)
        etiquette = ""
        try:
            from app.integrations.caspian.client import get_caspian_gateway

            gw = get_caspian_gateway()
            etiquette = gw.behavior_prompt_text()
        except Exception:
            etiquette = ""

        system_prompt = build_system_prompt(profile_text=profile_text, context=context, etiquette=etiquette)
        messages: list[dict] = [{"role": "system", "content": system_prompt}]
        for m in memory.recent_messages(self.user.id, limit=6)[::-1]:
            if m.role in ("user", "assistant"):
                messages.append({"role": m.role, "content": m.content})
        if not messages or messages[-1]["role"] != "user":
            messages.append({"role": "user", "content": text})

        reply = get_llm_client().chat(messages)
        if not reply:
            return ToolResult(text=self._demo_reply(ctx, text, memory), action="demo_reply")
        return ToolResult(text=reply.strip(), action="llm_reply")

    def _demo_reply(self, ctx: AgentContext, text: str, memory: ConversationMemory | None = None) -> str:
        """Offline, deterministic conversational reply (demo mode)."""
        low = text.lower()
        name = self.profile.get("name") or self.user.full_name or "there"

        # Handle follow-up queries like "give more", "more", "tell me more"
        if re.search(r"\b(give more|more|tell me more|expand|details|next)\b", low):
            return (
                f"Here are **additional high-impact topics** for your preparation, {name}:\n\n"
                "6. **System Design & Architecture**: Load balancers, caching (Redis), horizontal scaling, and SQL vs NoSQL DB choices.\n"
                "7. **Operating Systems**: Multithreading, deadlocks, process synchronization, and memory paging.\n"
                "8. **Computer Networks**: TCP vs UDP, 3-way handshake, HTTP/HTTPS headers, and DNS resolution flow.\n"
                "9. **Data Structures**: Graph traversal (BFS/DFS), Dynamic Programming (0/1 Knapsack, Longest Common Subsequence).\n"
                "10. **Behavioral STAR Example**: Prepare a story on resolving a technical conflict or handling a tough deadline."
            )

        if re.search(r"\b(hi|hello|hey|namaste)\b", low):
            return (
                f"Hi {name}! I'm **CampusMate**, your cross-channel student assistant. "
                f"I'm reachable on Telegram, Discord, email and the dashboard — all the same me. "
                f"Try: \"plan my study\", \"add a task\", \"set a reminder\", or \"what can you do?\"."
            )
        if re.search(r"\b(what can you do|help|commands|features)\b", low):
            return HELP_TEXT
        if re.search(r"\b(how are you|who are you)\b", low):
            return (
                f"I'm CampusMate, your AI student assistant. I live on multiple channels using the "
                "Caspian SDK — so you can reach me wherever you already chat. How can I help today?"
            )
        if re.search(r"\b(thank|thanks|awesome|great)\b", low):
            return "You're welcome! Let me know if you need anything else."
        if re.search(r"\b(what.*(do|study|prepare).*(today|tonight|now))\b", low):
            if memory:
                context = memory.build_context(self.user.id, limit=8)
                plan = _find_pending_interview(context)
                if plan:
                    return plan
            return (
                "Let's check your study plan for today. Tell me your exam subjects and dates "
                "and I'll lay out exactly what to study each day."
            )
        # Fall back to RAG if there's a knowledge base.
        from app.rag.retriever import format_sources, retrieve

        results = retrieve(self.db, text, top_k=2)
        if results:
            sources = format_sources(results)
            names = ", ".join(s["title"] for s in sources)
            return (
                f"Here's what I found from the college knowledge base ({names}):\n\n"
                + "\n\n".join(f"> {r['content'][:200]}..." for r in results[:2])
            )
        return (
            f"I'm here to help you study smarter, {name}. I can build study plans, manage tasks, "
            "set reminders, analyze your resume, prep you for interviews, and answer college "
            "questions. What would you like to do?"
        )
