"""Analytics API."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import User
from app.schemas import AnalyticsOut
from app.services.analytics_service import get_analytics

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("", response_model=AnalyticsOut)
def analytics(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> AnalyticsOut:
    """Aggregated usage analytics for the dashboard charts."""
    data = get_analytics(db, user_id=user.id)
    return AnalyticsOut(**data)
