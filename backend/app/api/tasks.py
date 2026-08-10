"""Tasks API: CRUD for student tasks."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import User
from app.schemas import TaskCreate, TaskOut, TaskUpdate
from app.services.task_service import (
    create_task,
    delete_task,
    get_task,
    list_tasks,
    update_task,
)
from app.utils.helpers import record_event

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.get("", response_model=list[TaskOut])
def get_tasks(
    status_filter: str | None = Query(default=None, alias="status"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TaskOut]:
    """List the student's tasks, optionally filtered by status."""
    return [
        TaskOut.model_validate(t)
        for t in list_tasks(db, user.id, status=status_filter)
    ]


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def add_task(
    body: TaskCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskOut:
    """Create a new task."""
    task = create_task(
        db,
        user_id=user.id,
        title=body.title,
        description=body.description,
        due_date=body.due_date,
        priority=body.priority,
        source_channel="dashboard",
    )
    record_event(db, "task_created", user_id=user.id, channel="dashboard",
                 payload={"task_id": task.id, "priority": task.priority})
    return TaskOut.model_validate(task)


@router.put("/{task_id}", response_model=TaskOut)
def edit_task(
    task_id: int,
    body: TaskUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskOut:
    """Update an existing task (partial update allowed)."""
    fields = body.model_dump(exclude_unset=True)
    task = update_task(db, user.id, task_id, fields)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskOut.model_validate(task)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_task(
    task_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Delete a task."""
    if not delete_task(db, user.id, task_id):
        raise HTTPException(status_code=404, detail="Task not found")
