"""User-Controlled AI Memory Service for CampusMate.

Manages short-term and long-term user memories and preferences.
Supports:
- Remember this (store memory)
- Forget this (delete specific memory)
- Show memory (list stored memories)
- Clear memory (purge all memories for user)
"""

from __future__ import annotations

from typing import Any
from sqlalchemy.orm import Session
from app.models import AIMemory, AuditLog


def remember_user_fact(db: Session, user_id: int, text: str) -> AIMemory:
    """Extract and persist a long-term preference or fact stated by the student."""
    cleaned = text.strip()
    key = "preference"
    if "night" in cleaned.lower():
        key = "study_time"
        val = "Prefers studying at night"
    elif "morning" in cleaned.lower():
        key = "study_time"
        val = "Prefers studying in the morning"
    else:
        val = cleaned.replace("remember that", "").replace("remember", "").strip()

    # Check existing memory for key or value
    existing = db.query(AIMemory).filter(AIMemory.user_id == user_id, AIMemory.key == key).first()
    if existing:
        existing.value = val
        memory = existing
    else:
        memory = AIMemory(user_id=user_id, memory_type="user_preference", key=key, value=val)
        db.add(memory)
    
    db.commit()
    db.refresh(memory)

    db.add(AuditLog(user_id=user_id, action="memory_remember", status="success", details={"key": key, "value": val}))
    db.commit()

    return memory


def forget_user_fact(db: Session, user_id: int, text: str) -> int:
    """Delete memories matching a target phrase or key."""
    low = text.lower()
    query = db.query(AIMemory).filter(AIMemory.user_id == user_id)
    if "study" in low or "time" in low or "night" in low:
        query = query.filter(AIMemory.key == "study_time")
    deleted_count = query.delete(synchronize_session=False)
    db.commit()

    db.add(AuditLog(user_id=user_id, action="memory_forget", status="success", details={"deleted_count": deleted_count}))
    db.commit()

    return deleted_count


def list_user_memories(db: Session, user_id: int) -> list[AIMemory]:
    """Retrieve all long-term memories stored for a user."""
    return db.query(AIMemory).filter(AIMemory.user_id == user_id).order_by(AIMemory.created_at.desc()).all()


def clear_user_memories(db: Session, user_id: int) -> int:
    """Purge all stored AI memories for privacy/user control."""
    count = db.query(AIMemory).filter(AIMemory.user_id == user_id).delete(synchronize_session=False)
    db.commit()

    db.add(AuditLog(user_id=user_id, action="memory_clear", status="success", details={"count": count}))
    db.commit()

    return count
