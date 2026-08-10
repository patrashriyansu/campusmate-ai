"""Study-plan generation and persistence.

The planner is deterministic and works offline (demo mode): given subjects,
exam dates and daily available hours it builds a day-by-day schedule using a
topic roadmap. It never depends on the LLM to produce a valid plan, which
makes the live demo reliable; the LLM (when enabled) is only used to polish
the plan's study notes.
"""

from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.models import StudyPlan

# Topic roadmaps per subject area. Ordered by a sensible study order.
TOPIC_ROADMAPS: dict[str, list[str]] = {
    "DSA": [
        "Arrays & Strings",
        "Hashing & Maps",
        "Two Pointers",
        "Stacks & Queues",
        "Linked Lists",
        "Binary Search",
        "Trees & BSTs",
        "Heaps",
        "Graphs & BFS/DFS",
        "Dynamic Programming",
        "Greedy Algorithms",
        "Tries & Advanced",
    ],
    "DBMS": [
        "SQL Basics & Queries",
        "Joins & Subqueries",
        "Normalization",
        "Indexing & Transactions",
        "ACID & Concurrency",
        "ER Models & Design",
    ],
    "OS": [
        "Processes & Threads",
        "Scheduling Algorithms",
        "Synchronization",
        "Deadlocks",
        "Memory Management",
        "File Systems & I/O",
    ],
    "CN": [
        "Layered Models (OSI/TCP-IP)",
        "Data Link Layer",
        "IP Addressing & Routing",
        "Transport Layer (TCP/UDP)",
        "Application Protocols",
        "Security Basics",
    ],
    "OOPS": [
        "Classes & Objects",
        "Encapsulation & Abstraction",
        "Inheritance & Polymorphism",
        "Interfaces & Abstract Classes",
        "Design Principles (SOLID)",
    ],
    "COA": [
        "Number Systems & Logic",
        "CPU & ALU",
        "Memory Hierarchy",
        "Pipelining",
        "I/O Organization",
    ],
    "MATH": [
        "Probability",
        "Statistics",
        "Combinatorics",
        "Linear Algebra Basics",
        "Calculus Basics",
    ],
    "APTITUDE": [
        "Quantitative Basics",
        "Logical Reasoning",
        "Verbal Ability",
        "Data Interpretation",
    ],
    "SYSTEM_DESIGN": [
        "Client-Server Basics",
        "APIs & Databases",
        "Caching & CDN",
        "Load Balancing & Scaling",
        "Design a Twitter-like App",
        "Design a Messaging App",
    ],
}

_DEFAULT_TOPICS: list[str] = [
    "Core concepts",
    "Important topics",
    "Problem practice",
    "Previous questions",
    "Revision & mock tests",
]


def _roadmap_for(subject: str) -> list[str]:
    """Best-effort topic roadmap for a free-text subject name."""
    key = subject.upper()
    for name, topics in TOPIC_ROADMAPS.items():
        if name in key or key in name:
            return topics
    if "LEET" in key or "CODE" in key or "CP" in key:
        return TOPIC_ROADMAPS["DSA"]
    return _DEFAULT_TOPICS


def build_plan(
    *,
    subjects: list[str],
    exam_dates: dict[str, date],
    daily_hours: float,
    start_date: date | None = None,
    goal: str = "",
) -> dict:
    """Generate a day-by-day study plan.

    Returns a dict like::

        {
          "days": [
            {"day": 1, "date": "2026-08-09", "sessions": [
                {"subject": "DSA", "topic": "Arrays & Strings", "hours": 2.0},
                ...
            ]},
          ],
          "summary": {...}
        }
    """
    start = start_date or date.today()
    plan_days: list[dict] = []

    # Order subjects by soonest exam first.
    def _sort_key(s: str) -> date:
        return exam_dates.get(s) or (start + timedelta(days=30))

    ordered = sorted(subjects, key=_sort_key)
    roadmaps = {s: _roadmap_for(s) for s in ordered}

    # A simple round-robin over subjects; each subject advances its roadmap
    # until all topics are covered, then cycles into revision.
    day_idx = 0
    cursor = {s: 0 for s in ordered}
    for s in ordered:
        if cursor[s] >= len(roadmaps[s]):
            cursor[s] = 0
    while True:
        # Stop when every subject has been fully covered once (2 passes total:
        # one for topics, one for revision/mock).
        if all(cursor[s] >= len(roadmaps[s]) * 2 for s in ordered):
            break
        sessions: list[dict] = []
        hours_left = daily_hours
        for s in ordered:
            topics = roadmaps[s]
            if cursor[s] < len(topics):
                topic = topics[cursor[s]]
                cursor[s] += 1
            else:
                topic = "Revision & mock tests"
                cursor[s] += 1
            slot = round(min(hours_left, max(daily_hours / max(len(ordered), 1), 1.0)), 2)
            if slot <= 0:
                break
            sessions.append({"subject": s, "topic": topic, "hours": slot})
            hours_left -= slot
        if not sessions:
            break
        day_idx += 1
        plan_days.append(
            {
                "day": day_idx,
                "date": (start + timedelta(days=day_idx - 1)).isoformat(),
                "sessions": sessions,
            }
        )

    covered_topics = {s: roadmaps[s][: cursor[s]] if cursor[s] < len(roadmaps[s]) * 2 else roadmaps[s] for s in ordered}
    return {
        "days": plan_days,
        "summary": {
            "subjects": ordered,
            "exam_dates": {k: v.isoformat() for k, v in exam_dates.items()},
            "daily_hours": daily_hours,
            "total_days": len(plan_days),
            "covered_topics": covered_topics,
            "goal": goal,
        },
    }


def create_study_plan(
    db: Session,
    *,
    user_id: int,
    subjects: list[str],
    exam_dates: dict[str, date],
    daily_hours: float,
    start_date: date | None = None,
    title: str = "Study Plan",
    goal: str = "",
) -> StudyPlan:
    plan_data = build_plan(
        subjects=subjects,
        exam_dates=exam_dates,
        daily_hours=daily_hours,
        start_date=start_date,
        goal=goal,
    )
    plan = StudyPlan(
        user_id=user_id,
        title=title,
        goal=goal,
        daily_hours=daily_hours,
        start_date=start_date or date.today(),
        exam_dates={k: v.isoformat() for k, v in exam_dates.items()},
        plan=plan_data,
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan


def list_study_plans(db: Session, user_id: int) -> list[StudyPlan]:
    return (
        db.query(StudyPlan)
        .filter(StudyPlan.user_id == user_id)
        .order_by(StudyPlan.created_at.desc())
        .all()
    )


def get_study_plan(db: Session, user_id: int, plan_id: int) -> StudyPlan | None:
    return (
        db.query(StudyPlan)
        .filter(StudyPlan.id == plan_id, StudyPlan.user_id == user_id)
        .first()
    )


def delete_study_plan(db: Session, user_id: int, plan_id: int) -> bool:
    plan = get_study_plan(db, user_id, plan_id)
    if plan is None:
        return False
    db.delete(plan)
    db.commit()
    return True


def update_study_plan(
    db: Session,
    user_id: int,
    plan_id: int,
    fields: dict,
) -> StudyPlan | None:
    plan = get_study_plan(db, user_id, plan_id)
    if plan is None:
        return None
    for key, value in fields.items():
        if value is not None and hasattr(plan, key):
            setattr(plan, key, value)
    db.commit()
    db.refresh(plan)
    return plan
