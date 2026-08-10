"""Background reminder scheduler.

A lightweight daemon thread polls for due reminders and asks
NotificationService to deliver them through Caspian. No third-party scheduler
dependency needed. Clear, honest status transitions:
scheduled -> sent (Caspian confirmed) | failed (with error text).
"""

from __future__ import annotations

import logging
import threading
import time
from datetime import datetime, timezone

from app.core.config import settings
from app.core.database import SessionLocal
from app.services.reminder_service import due_reminders, mark_reminder

logger = logging.getLogger(__name__)

_loop_thread: threading.Thread | None = None
_running = threading.Event()


def _tick() -> None:
    db = SessionLocal()
    try:
        from app.integrations.notifications.service import NotificationService

        reminders = due_reminders(db, datetime.now(timezone.utc))
        if reminders:
            svc = NotificationService()
            for reminder in reminders:
                try:
                    svc.deliver_reminder(db, reminder)
                except Exception as exc:  # noqa: BLE001
                    logger.exception("reminder delivery failed")
                    mark_reminder(db, reminder, status="failed", error=str(exc))
    finally:
        db.close()


def _loop() -> None:
    logger.info("Reminder scheduler started (every %ss)", settings.reminder_poll_interval_seconds)
    while _running.is_set():
        try:
            _tick()
        except Exception as exc:  # noqa: BLE001
            logger.exception("reminder scheduler tick error: %s", exc)
        time.sleep(settings.reminder_poll_interval_seconds)
    logger.info("Reminder scheduler stopped")


def start_scheduler() -> threading.Thread | None:
    """Start the background scheduler once. Returns the thread (or None)."""
    global _loop_thread
    if not settings.notification_scheduler_enabled:
        logger.info("Reminder scheduler disabled (NOTIFICATION_SCHEDULER_ENABLED=false)")
        return None
    if _loop_thread and _loop_thread.is_alive():
        return _loop_thread
    _running.set()
    _loop_thread = threading.Thread(target=_loop, name="reminder-scheduler", daemon=True)
    _loop_thread.start()
    return _loop_thread
