"""Interview preparation service: mock interview flow with scoring.

Deterministic question bank + keyword-based answer scoring works offline so
the demo is reliable. When the LLM is enabled it evaluates answers with more
nuance (see agent.interview_evaluator).
"""

from __future__ import annotations

import random
import re

from sqlalchemy.orm import Session

from app.models import InterviewSession

TECHNICAL_QUESTIONS = [
    "Explain the difference between an array and a linked list. When would you use each?",
    "How do you reverse a linked list in-place? Walk me through the approach.",
    "What is the time complexity of binary search and why?",
    "Explain how hash maps work and how collisions are handled.",
    "Describe the difference between processes and threads.",
    "What is a deadlock? How do you prevent it?",
    "Explain how a TCP three-way handshake works.",
    "What is the difference between an abstract class and an interface?",
    "How would you design a URL shortener? Walk me through the system design.",
    "What are the ACID properties of a database?",
    "Explain the difference between SQL and NoSQL databases.",
    "How does garbage collection work in modern languages?",
    "What is dependency injection and why is it useful?",
    "Explain caching and when you would use a cache.",
    "What is Big-O notation? Give an example.",
    "How would you detect a cycle in a linked list?",
    "Explain how indexes work in databases.",
    "What is the difference between GET and POST in HTTP?",
    "Describe a time you had to debug a difficult production issue.",
    "What is the CAP theorem?",
]

BEHAVIORAL_QUESTIONS = [
    "Tell me about your most challenging project and how you overcame obstacles.",
    "Describe a time you worked in a team to deliver something under a tight deadline.",
    "Tell me about a time you failed and what you learned from it.",
    "How do you handle disagreements with a teammate or manager?",
    "Why do you want to work at this company?",
    "Describe your strongest technical skill and how you built it.",
    "Tell me about a time you took initiative beyond your assigned work.",
    "How do you stay up to date with new technology?",
    "Describe a situation where you had to explain a complex idea to a non-technical person.",
    "Where do you see yourself in five years?",
]

PROJECT_QUESTIONS = [
    "Walk me through one of your projects from design to deployment.",
    "What was the hardest technical problem in your project and how did you solve it?",
    "How would you scale your project to 10x the users?",
    "What engineering trade-offs did you make in your project?",
    "If you redesigned your project today, what would you do differently?",
]

STAR_KEYWORDS = [
    "situation", "task", "action", "result", "impact", "because", "so", "therefore",
    "i did", "i built", "i designed", "i implemented", "measured", "reduced", "improved",
    "increased", "led", "collaborated", "team", "deadline", "learned", "fixed",
]

ANSWER_KEYWORDS = [
    "i", "we", "first", "then", "because", "result", "example", "using", "built",
    "designed", "implemented", "tested", "solved", "learned", "impact",
]


def _score_answer(answer: str) -> tuple[int, str]:
    """Heuristic 0-100 score with short feedback (offline-safe)."""
    length = len(answer.strip())
    if length < 40:
        score = 25
        feedback = "Your answer is quite short. Expand it with context, action and result."
    else:
        score = 45
        feedback = "Good effort. Structure it clearly (what, how, result)."
    hits = sum(1 for k in ANSWER_KEYWORDS if k in answer.lower())
    score += min(hits * 3, 30)
    structure = answer.count(".") + answer.count("\n")
    score += min(structure, 10)
    if re.search(r"\b\d+(%|x|seconds|ms|minutes|hours|dollars|users|requests)\b", answer.lower()):
        score += 8
        feedback = "Nice use of measurable impact."
    elif score >= 70:
        feedback = "Strong structure and clear reasoning."
    if re.search(r"i (don't|dont|wasn't|was not).*(know|sure)|not sure|unsure", answer.lower()):
        score = max(score - 10, 0)
        feedback = "Be more confident and concrete about your contribution."
    return min(score, 100), feedback


def _improvement_for(answer: str, score: int) -> str:
    if score >= 85:
        return "Great answer. Keep the same structure in the real interview."
    tips = []
    if len(answer.strip()) < 80:
        tips.append("Lengthen your answer with a concrete example.")
    if not any(k in answer.lower() for k in ["result", "impact", "outcome"]):
        tips.append("End with the measurable result or impact.")
    if not any(k in answer.lower() for k in ["i", "my"]):
        tips.append("Use 'I' statements to make your personal contribution clear.")
    if not any(k in answer.lower() for k in ["first", "then", "next", "after"]):
        tips.append("Sequence your answer with steps (first / then / finally).")
    if not tips:
        tips.append("Keep practicing timing; aim for a 60-90 second answer.")
    return " ".join(tips)


def generate_questions(company: str, role: str, experience_level: str) -> list[str]:
    """Build a balanced mock-interview question list."""
    tech = TECHNICAL_QUESTIONS[:]
    beh = BEHAVIORAL_QUESTIONS[:]
    proj = PROJECT_QUESTIONS[:]
    rng = random.Random(f"{company}|{role}|{experience_level}")  # deterministic per session
    rng.shuffle(tech)
    rng.shuffle(beh)
    rng.shuffle(proj)
    n_tech = 4 if experience_level.lower() in ("fresher", "intern", "entry") else 5
    questions = tech[:n_tech] + beh[:2] + proj[:1]
    return questions[:8]


def default_topic_plan(company: str, role: str) -> dict:
    return {
        "company": company or "Target company",
        "role": role or "Software Engineering",
        "technical_topics": [
            "Arrays & Strings", "Hashing", "Trees & Graphs", "Dynamic Programming",
        ],
        "cs_fundamentals": ["OS", "DBMS", "Networks", "OOPS"],
        "behavioral": ["STAR method", "Project walkthrough"],
    }


def start_session(
    db: Session,
    *,
    user_id: int,
    company: str = "",
    role: str = "",
    experience_level: str = "",
) -> InterviewSession:
    questions = generate_questions(company, role, experience_level)
    session = InterviewSession(
        user_id=user_id,
        company=company,
        role=role,
        experience_level=experience_level,
        status="active",
        question_index=0,
        questions=questions,
        topic_plan=default_topic_plan(company, role),
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def current_question(session: InterviewSession) -> str | None:
    idx = session.question_index
    if session.status != "active" or idx >= len(session.questions):
        return None
    return session.questions[idx]


def evaluate_answer(
    db: Session,
    session: InterviewSession,
    answer: str,
    *,
    llm_eval: tuple[int, str, str] | None = None,
) -> dict:
    """Score an answer, advance the session, and return feedback + next question."""
    if llm_eval:
        score, feedback, improvement = llm_eval
    else:
        score, feedback = _score_answer(answer)
        improvement = _improvement_for(answer, score)

    idx = session.question_index
    session.question_index += 1
    next_q = None
    status = "active"
    if session.question_index >= len(session.questions):
        status = "completed"
        session.status = status
    else:
        next_q = session.questions[session.question_index]
    db.commit()
    return {
        "score": score,
        "feedback": feedback,
        "improvement": improvement,
        "next_question": next_q,
        "session_status": status,
        "question_index": idx,
    }


def latest_active_session(db: Session, user_id: int) -> InterviewSession | None:
    return (
        db.query(InterviewSession)
        .filter(InterviewSession.user_id == user_id, InterviewSession.status == "active")
        .order_by(InterviewSession.created_at.desc())
        .first()
    )
