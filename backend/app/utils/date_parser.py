"""Natural-language date/time parsing for reminders, tasks and study plans.

Handles the phrases students actually type, e.g. "tomorrow at 8 PM",
"next monday", "friday 10am", "in 3 days", "today at noon".
"""

from __future__ import annotations

import re
from datetime import date, datetime, time, timedelta

_DAY_NAMES = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}
_DAY_ALIASES = {
    "mon": 0,
    "tue": 1,
    "tues": 1,
    "wed": 2,
    "thu": 3,
    "thur": 3,
    "thurs": 3,
    "fri": 4,
    "sat": 5,
    "sun": 6,
}
_DAY_NAMES.update(_DAY_ALIASES)

_TIME_RE = re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm|a\.m\.|p\.m\.)?\b", re.IGNORECASE)


def _parse_time(text: str) -> time | None:
    """Extract a time-of-day like 8pm / 8 PM / 20:30 / noon / midnight.

    ``text`` may be any phrase; the regex allows whitespace between the hour
    and the meridiem so "at 8 PM" is correctly read as 20:00.
    """
    lower = text.lower().replace(".", "")
    if re.search(r"\b(noon|midday)\b", lower):
        return time(12, 0)
    if re.search(r"\bmidnight\b", lower):
        return time(0, 0)
    m = _TIME_RE.search(lower)
    if not m:
        return None
    hour = int(m.group(1))
    minute = int(m.group(2) or 0)
    meridiem = m.group(3)
    if meridiem:
        if meridiem.startswith("p") and hour < 12:
            hour += 12
        if meridiem.startswith("a") and hour == 12:
            hour = 0
    elif hour <= 12:
        # Bare hour ("at 7") -> 7:00; keep as-is.
        pass
    if 0 <= hour <= 23 and 0 <= minute <= 59:
        return time(hour, minute)
    return None


def _parse_day_offset(tokens: list[str], today: date) -> tuple[date, list[str]]:
    """Return a target date and the remaining tokens after consuming a day phrase."""
    text = " ".join(tokens)
    lower = text.lower()
    target = today

    if re.search(r"\bthe day after tomorrow\b", lower):
        return today + timedelta(days=2), re.split(r"the day after tomorrow", text, flags=re.I)
    if re.search(r"\btomorrow\b", lower):
        return today + timedelta(days=1), re.split(r"tomorrow", text, flags=re.I)
    if re.search(r"\btonight\b", lower):
        return today + timedelta(days=1), re.split(r"tonight", text, flags=re.I)
    if re.search(r"\btoday\b", lower):
        return today, re.split(r"today", text, flags=re.I)
    if re.search(r"\btmrw\b|\btmr\b", lower):
        return today + timedelta(days=1), text

    m = re.search(r"\bin (\d+)\s+(day|days|hour|hours|week|weeks)\b", lower)
    if m:
        n = int(m.group(1))
        unit = m.group(2)
        delta = timedelta(days=n * 7 if "week" in unit else n)
        return today + delta, text

    m = re.search(r"\b(?:this |next |coming )?(monday|tuesday|wednesday|thursday|friday|saturday|sunday|mon|tue|tues|wed|thu|thur|thurs|fri|sat|sun)\b", lower)
    if m:
        name = m.group(1)
        offset = (_DAY_NAMES[name] - today.weekday()) % 7
        if "next" in m.group(0).lower():
            offset = offset + 7 if offset <= 0 else offset + 7
            # "next" always means the following occurrence
            return today + timedelta(days=offset), text
        if offset == 0 and not re.search(r"\bthis\b", m.group(0).lower()):
            offset = 7
        return today + timedelta(days=offset), text

    return target, tokens


def parse_datetime(text: str, now: datetime | None = None) -> datetime | None:
    """Parse a fuzzy date/time expression into an aware datetime, or None.

    Example inputs:
        "tomorrow at 8 PM", "next monday 9am", "friday 10:30 am",
        "in 3 days at noon", "tonight at 7"
    """
    now = now or datetime.now().astimezone()
    today = now.date()
    tokens = re.findall(r"\S+", text)

    target_date, remaining_tokens = _parse_day_offset(tokens, today)
    remaining_text = (
        remaining_tokens
        if isinstance(remaining_tokens, str)
        else " ".join(remaining_tokens)
    )
    target_time = _parse_time(remaining_text)

    dt = datetime.combine(target_date, target_time or time(9, 0))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=now.tzinfo)

    # If only a time was given and it already passed, assume tomorrow.
    if target_time and not any(re.search(r"\b(today|tomorrow|next|monday|tuesday|wednesday|thursday|friday|saturday|sunday|tonight|in \d)", t.lower()) for t in tokens):
        if dt < now:
            dt += timedelta(days=1)
    return dt
