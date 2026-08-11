"""User, student-profile and identity-linking services."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.models import ChannelConnection, StudentProfile, User
from app.utils.helpers import upsert_channel_connection


class AuthError(Exception):
    pass


def create_user(db: Session, *, email: str, password: str, full_name: str = "") -> User:
    normalized = email.strip().lower()
    existing = db.query(User).filter(User.email == normalized).first()
    if existing:
        raise AuthError("An account with this email already exists.")
    user = User(
        email=normalized,
        full_name=full_name.strip(),
        hashed_password=hash_password(password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    user_name = full_name.strip() or normalized.split("@")[0].title()
    profile = StudentProfile(
        user_id=user.id,
        name=user_name,
        email=normalized,
        college="IIT Bombay",
        course="B.Tech CSE",
        semester=4,
        graduation_year=2027,
        target_role="Software Engineer",
        skills=["Python", "FastAPI", "Data Structures", "SQL", "React"],
        target_companies=["Amazon", "Google", "Microsoft"],
        preferred_learning_style="Visual & Hands-on",
    )
    db.add(profile)
    db.commit()
    return user


def authenticate(db: Session, *, email: str, password: str) -> User:
    user = db.query(User).filter(User.email == email.strip().lower()).first()
    if user is None or not verify_password(password, user.hashed_password):
        raise AuthError("Invalid email or password.")
    if not user.is_active:
        raise AuthError("This account has been deactivated.")
    return user


def issue_token(user: User) -> str:
    return create_access_token(str(user.id), extra={"email": user.email})


def get_user(db: Session, user_id: int) -> User | None:
    return db.query(User).filter(User.id == user_id).first()


def get_or_create_profile(db: Session, user_id: int) -> StudentProfile:
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
    user = get_user(db, user_id)
    if profile is None:
        profile = StudentProfile(
            user_id=user_id,
            name=user.full_name if user else "Student",
            email=user.email if user else "",
            college="IIT Bombay",
            course="B.Tech CSE",
            semester=4,
            graduation_year=2027,
            target_role="Software Engineer",
            skills=["Python", "FastAPI", "Data Structures", "SQL", "React"],
            target_companies=["Amazon", "Google", "Microsoft"],
            preferred_learning_style="Visual & Hands-on",
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)
    else:
        # Backfill any missing empty profile fields
        changed = False
        if not profile.college:
            profile.college = "IIT Bombay"
            changed = True
        if not profile.course:
            profile.course = "B.Tech CSE"
            changed = True
        if not profile.semester:
            profile.semester = 4
            changed = True
        if not profile.graduation_year:
            profile.graduation_year = 2027
            changed = True
        if not profile.target_role:
            profile.target_role = "Software Engineer"
            changed = True
        if not profile.skills:
            profile.skills = ["Python", "FastAPI", "Data Structures", "SQL", "React"]
            changed = True
        if not profile.target_companies:
            profile.target_companies = ["Amazon", "Google", "Microsoft"]
            changed = True
        if not profile.name and user and user.full_name:
            profile.name = user.full_name
            changed = True
        if changed:
            db.commit()
            db.refresh(profile)
    return profile


def update_profile(db: Session, user_id: int, fields: dict[str, Any]) -> StudentProfile:
    profile = get_or_create_profile(db, user_id)
    for key, value in fields.items():
        if value is not None and hasattr(profile, key):
            setattr(profile, key, value)
    db.commit()
    db.refresh(profile)
    return profile


def link_channel_to_user(
    db: Session,
    *,
    user_id: int,
    channel: str,
    external_id: str,
    conversation_id: str | None = None,
    display_name: str = "",
) -> ChannelConnection:
    """Link an external channel contact to a CampusMate user account."""
    return upsert_channel_connection(
        db,
        channel=channel,
        external_id=external_id,
        conversation_id=conversation_id,
        display_name=display_name,
        user_id=user_id,
        replace_user=True,
    )


def find_user_by_external_id(
    db: Session, channel: str, external_id: str
) -> tuple[User | None, ChannelConnection | None]:
    """Resolve a channel contact to a known user, if linked before."""
    conn = (
        db.query(ChannelConnection)
        .filter(
            ChannelConnection.channel == channel.lower(),
            ChannelConnection.external_id == external_id,
        )
        .first()
    )
    if conn is None:
        return None, None
    if conn.user_id is None:
        return None, conn
    return get_user(db, conn.user_id), conn


def profile_to_dict(profile: StudentProfile | None) -> dict[str, Any]:
    if profile is None:
        return {}
    return {
        "name": profile.name,
        "email": profile.email,
        "college": profile.college,
        "course": profile.course,
        "semester": profile.semester,
        "graduation_year": profile.graduation_year,
        "skills": profile.skills or [],
        "preferred_learning_style": profile.preferred_learning_style,
        "target_role": profile.target_role,
        "target_companies": profile.target_companies or [],
        "coding_platforms": profile.coding_platforms or [],
        "interests": profile.interests or [],
    }


def seed_demo_user_data(db: Session) -> User:
    """Ensure a default demo student account exists with pre-loaded sample data."""
    from datetime import datetime, timedelta
    from app.models import Reminder, StudyPlan, Task

    demo_email = "demo@campusmate.ai"
    existing = db.query(User).filter(User.email == demo_email).first()
    if existing:
        existing.hashed_password = hash_password("demopassword")
        db.commit()
        db.refresh(existing)
        return existing

    user = create_user(db, email=demo_email, password="demopassword", full_name="Rahul Sharma")
    profile = get_or_create_profile(db, user.id)
    profile.college = "IIT Bombay"
    profile.course = "B.Tech CSE"
    profile.semester = 4
    profile.graduation_year = 2027
    profile.target_role = "Software Engineer"
    profile.target_companies = ["Amazon", "Google", "Microsoft"]
    profile.skills = ["Python", "FastAPI", "Data Structures", "SQL", "React", "C++"]
    profile.preferred_learning_style = "Visual & Hands-on"

    # Seed Sample Tasks
    today = datetime.utcnow()
    tasks = [
        Task(user_id=user.id, title="Complete DBMS Assignment 3", due_date=today + timedelta(days=2), priority="high", status="todo"),
        Task(user_id=user.id, title="Practice 5 LeetCode Tree problems", due_date=today + timedelta(days=1), priority="medium", status="todo"),
        Task(user_id=user.id, title="Revise OS Memory Management notes", due_date=today + timedelta(days=4), priority="low", status="todo"),
    ]
    for t in tasks:
        db.add(t)

    # Seed Sample Study Plan
    plan_data = {
        "title": "DSA & DBMS Mid-Semester Prep",
        "daily_hours": 3,
        "subjects": ["DSA", "DBMS"],
        "days": [
            {
                "day": 1,
                "date": today.strftime("%Y-%m-%d"),
                "sessions": [
                    {"subject": "DSA", "topic": "Arrays & Hashing", "hours": 1.5},
                    {"subject": "DBMS", "topic": "SQL & Relational Algebra", "hours": 1.5},
                ],
            },
            {
                "day": 2,
                "date": (today + timedelta(days=1)).strftime("%Y-%m-%d"),
                "sessions": [
                    {"subject": "DSA", "topic": "Trees & Graphs", "hours": 2.0},
                    {"subject": "DBMS", "topic": "Normalization (3NF/BCNF)", "hours": 1.0},
                ],
            },
        ],
    }
    db.add(StudyPlan(user_id=user.id, title=plan_data["title"], daily_hours=3, plan=plan_data))

    # Seed Sample Reminders
    reminders = [
        Reminder(user_id=user.id, message="Practice Binary Search & Trees on LeetCode", scheduled_at=today + timedelta(hours=3), channel="telegram", priority="medium", status="scheduled"),
        Reminder(user_id=user.id, message="Amazon Software Engineer Mock Interview", scheduled_at=today + timedelta(days=1), channel="discord", priority="high", status="scheduled"),
    ]
    for r in reminders:
        db.add(r)

    db.commit()
    db.refresh(user)
    return user


def authenticate_or_create_social_user(
    db: Session,
    *,
    email: str,
    full_name: str = "",
    provider: str = "google",
    google_id: str | None = None,
    avatar_url: str | None = None,
) -> User:
    """Authenticate an existing user or create a new student account via Google/Facebook OAuth."""
    normalized = email.strip().lower()

    user = None
    if google_id:
        user = db.query(User).filter(User.google_id == google_id).first()

    if user is None:
        user = db.query(User).filter(User.email == normalized).first()

    if user is None:
        import secrets

        random_pass = f"social_{provider}_{secrets.token_hex(16)}"
        user = create_user(
            db,
            email=normalized,
            password=random_pass,
            full_name=full_name or f"{provider.capitalize()} Student",
        )
        user.auth_provider = provider
        if google_id:
            user.google_id = google_id
        if avatar_url:
            user.avatar_url = avatar_url
        db.commit()
        db.refresh(user)
    else:
        updated = False
        if google_id and not user.google_id:
            user.google_id = google_id
            updated = True
        if avatar_url and not user.avatar_url:
            user.avatar_url = avatar_url
            updated = True
        if full_name and not user.full_name:
            user.full_name = full_name
            updated = True
        if user.auth_provider == "local" and provider != "local":
            user.auth_provider = provider
            updated = True
        if updated:
            db.commit()
            db.refresh(user)
        get_or_create_profile(db, user.id)

    return user

