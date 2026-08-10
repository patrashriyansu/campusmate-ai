"""Task management service."""

from __future__ import annotations

from datetime import date

from sqlalchemy.orm import Session

from app.models import Task


def create_task(
    db: Session,
    *,
    user_id: int,
    title: str,
    description: str = "",
    due_date: date | None = None,
    priority: str = "medium",
    source_channel: str = "dashboard",
) -> Task:
    task = Task(
        user_id=user_id,
        title=title,
        description=description,
        due_date=due_date,
        priority=priority,
        source_channel=source_channel,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def list_tasks(db: Session, user_id: int, status: str | None = None) -> list[Task]:
    q = db.query(Task).filter(Task.user_id == user_id)
    if status:
        q = q.filter(Task.status == status)
    return q.order_by(Task.due_date.is_(None), Task.due_date.asc(), Task.created_at.desc()).all()


def get_task(db: Session, user_id: int, task_id: int) -> Task | None:
    return (
        db.query(Task)
        .filter(Task.id == task_id, Task.user_id == user_id)
        .first()
    )


def update_task(
    db: Session, user_id: int, task_id: int, fields: dict
) -> Task | None:
    task = get_task(db, user_id, task_id)
    if task is None:
        return None
    for key, value in fields.items():
        if value is not None and hasattr(task, key):
            setattr(task, key, value)
    db.commit()
    db.refresh(task)
    return task


def delete_task(db: Session, user_id: int, task_id: int) -> bool:
    task = get_task(db, user_id, task_id)
    if task is None:
        return False
    db.delete(task)
    db.commit()
    return True


def dashboard_counts(db: Session, user_id: int) -> dict:
    from sqlalchemy import func

    return {
        "total": db.query(func.count(Task.id)).filter(Task.user_id == user_id).scalar() or 0,
        "todo": db.query(func.count(Task.id)).filter(Task.user_id == user_id, Task.status == "todo").scalar() or 0,
        "in_progress": db.query(func.count(Task.id)).filter(Task.user_id == user_id, Task.status == "in_progress").scalar() or 0,
        "completed": db.query(func.count(Task.id)).filter(Task.user_id == user_id, Task.status == "completed").scalar() or 0,
    }
