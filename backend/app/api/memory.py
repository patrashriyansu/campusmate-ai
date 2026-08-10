"""User-Controlled AI Memory REST API."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import User
from app.services.memory_service import (
    clear_user_memories,
    forget_user_fact,
    list_user_memories,
    remember_user_fact,
)

router = APIRouter(prefix="/api/memory", tags=["memory"])


class MemoryCreateRequest(BaseModel):
    text: str


class MemoryForgetRequest(BaseModel):
    text: str


@router.get("")
def get_memories(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """List all long-term memories for the current user."""
    memories = list_user_memories(db, user.id)
    return [
        {
            "id": m.id,
            "key": m.key,
            "value": m.value,
            "memory_type": m.memory_type,
            "created_at": m.created_at,
        }
        for m in memories
    ]


@router.post("/remember", status_code=status.HTTP_201_CREATED)
def remember_fact(
    body: MemoryCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Store a long-term memory or preference."""
    mem = remember_user_fact(db, user.id, body.text)
    return {
        "status": "success",
        "message": f"Remembered: {mem.value}",
        "memory": {"id": mem.id, "key": mem.key, "value": mem.value},
    }


@router.post("/forget")
def forget_fact(
    body: MemoryForgetRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Forget a specific memory or preference matching text."""
    count = forget_user_fact(db, user.id, body.text)
    return {"status": "success", "deleted_count": count}


@router.delete("/clear")
def clear_all(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Clear all AI memories stored for the current user."""
    count = clear_user_memories(db, user.id)
    return {"status": "success", "cleared_count": count}
