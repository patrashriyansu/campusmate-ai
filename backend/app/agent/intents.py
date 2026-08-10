"""Deterministic intent detection for CampusMate.

Keyword/pattern based so it works offline (demo mode) and is fully
testable. The LLM (when enabled) only helps when the deterministic matcher
cannot decide, but the deterministic path is always authoritative.
"""

from __future__ import annotations

import re

from enum import Enum


class Intent(str, Enum):
    GENERAL_CHAT = "GENERAL_CHAT"
    GREETING = "GREETING"
    STUDY_PLAN = "STUDY_PLAN"
    EXAM_PREPARATION = "EXAM_PREPARATION"
    ASSIGNMENT = "ASSIGNMENT"
    DEADLINE = "DEADLINE"
    REMINDER = "REMINDER"
    CAREER = "CAREER"
    RESUME = "RESUME"
    INTERVIEW = "INTERVIEW"
    CODING = "CODING"
    COLLEGE_INFO = "COLLEGE_INFO"
    DOCUMENT_QUERY = "DOCUMENT_QUERY"
    TASK_MANAGEMENT = "TASK_MANAGEMENT"
    SCHEDULE = "SCHEDULE"
    PROFILE = "PROFILE"
    HELP = "HELP"
    CHANNELS = "CHANNELS"
    LINK_ACCOUNT = "LINK_ACCOUNT"
    SMART_REACH = "SMART_REACH"
    MOCK_INTERVIEW = "MOCK_INTERVIEW"
    DASHBOARD = "DASHBOARD"
    THANKS = "THANKS"
    CANCEL = "CANCEL"
    MEMORY_REMEMBER = "MEMORY_REMEMBER"
    MEMORY_FORGET = "MEMORY_FORGET"
    MEMORY_SHOW = "MEMORY_SHOW"


_RULES: list[tuple[Intent, re.Pattern]] = [
    (Intent.HELP, re.compile(r"^(help|/help|what can you do|how do i use|commands|/start)", re.I)),
    (Intent.MEMORY_REMEMBER, re.compile(r"^(remember that|remember|save preference|keep in mind)\b", re.I)),
    (Intent.MEMORY_FORGET, re.compile(r"^(forget that|forget my|remove memory|clear preference)\b", re.I)),
    (Intent.MEMORY_SHOW, re.compile(r"^(show what you remember|what do you remember|my memories|show memory|clear my memory)\b", re.I)),
    (Intent.LINK_ACCOUNT, re.compile(r"(/link|/connect|link my|connect my)\b", re.I)),
    (Intent.CHANNELS, re.compile(r"(/channels|which channels|where can i reach|connected channels|channel status)", re.I)),
    (Intent.GREETING, re.compile(r"^(hi|hii+|hello|hey|yo|good (morning|afternoon|evening)|namaste|what'?s up)\b", re.I)),
    (Intent.THANKS, re.compile(r"^(thanks|thank you|thx|thank you so much|awesome|great|perfect|nice)\b", re.I)),
    (Intent.CANCEL, re.compile(r"^(cancel|/cancel|stop|never mind|forget it)\b", re.I)),
    (Intent.SMART_REACH, re.compile(r"(notify|notification|send me|inform me|reach me|alert me|tell me (on|over)|ping me)", re.I)),
    (Intent.MOCK_INTERVIEW, re.compile(r"(mock interview|interview practice|practice interview|start the interview|ask me a question)", re.I)),
    (Intent.INTERVIEW, re.compile(r"(interview|on-site|hr round|technical round|placement|why do you want)", re.I)),
    (Intent.RESUME, re.compile(r"(resume|cv|ats |cover letter)", re.I)),
    (Intent.STUDY_PLAN, re.compile(r"(study plan|study schedule|plan my study|how should i study|plan for|study for|time table|timetable|preparation plan|weekly plan)", re.I)),
    (Intent.EXAM_PREPARATION, re.compile(r"(exam|test|quiz|viva|end semester|mid.?sem|prep for|prepare for|what should i (study|prepare|revise)|revision|syllabus)", re.I)),
    (Intent.REMINDER, re.compile(r"(remind me|reminder|remind|alert me at|ping me at|notify me at|set.*reminder|wake me)", re.I)),
    (Intent.CODING, re.compile(r"(leetcode|codeforces|hackerrank|gfg|geeksforgeeks|coding practice|competitive programming|dsa|data structures|algorithms|binary search|dynamic programming|two pointer|linked list|coding)", re.I)),
    (Intent.ASSIGNMENT, re.compile(r"(assignment|homework|project submission|lab manual|report submission)", re.I)),
    (Intent.DEADLINE, re.compile(r"(deadline|due on|due by|due date|submission date|last date|final date|deadline)", re.I)),
    (Intent.TASK_MANAGEMENT, re.compile(r"(add task|create task|new task|my tasks|list tasks|mark.*done|complete task|task.*(done|finished)|to-do|todo|to do|add.*task)", re.I)),
    (Intent.DOCUMENT_QUERY, re.compile(r"(document|documents needed|required documents|checklist|what.*need|what.*required|eligib|guidelines|rule|notice|procedure|process for|documents)", re.I)),
    (Intent.COLLEGE_INFO, re.compile(r"(college|university|campus|hostel|library|placement cell|faculty|registrar|academic calendar|semester dates|fee|scholarship|internship registration|internship offer)", re.I)),
    (Intent.CAREER, re.compile(r"(career|job|role|which role|target role|career path|job profile|which company|companies)", re.I)),
    (Intent.PROFILE, re.compile(r"(my profile|update profile|set my|profile|my course|my college|my semester|my name is|i am |i'm |i study|i am studying)", re.I)),
    (Intent.DASHBOARD, re.compile(r"(dashboard|today'?s plan|what'?s today|today's focus|summary|overview)", re.I)),
    (Intent.SCHEDULE, re.compile(r"(schedule|calendar|what'?s (on|up)|what's coming|upcoming)", re.I)),
]

# Phrases that look time-related but are more likely exam/study talk.
_TIME_ONLY_HINT = re.compile(r"\b(remind|deadline|due|submission)\b", re.I)


def detect_intent(text: str) -> Intent:
    """Return the best-matching intent for a user message."""
    cleaned = text.strip()
    for intent, pattern in _RULES:
        if pattern.search(cleaned):
            return intent
    return Intent.GENERAL_CHAT
