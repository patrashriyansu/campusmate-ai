"""Notification service + reminder scheduler (Smart Reach)."""

from app.integrations.notifications.scheduler import start_scheduler
from app.integrations.notifications.service import NotificationService

__all__ = ["NotificationService", "start_scheduler"]
