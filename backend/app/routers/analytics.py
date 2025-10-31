from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List

from ..database import get_db
from ..dependencies import get_analytics_service
from ..services.analytics_service import AnalyticsService
from ..auth import get_current_user_id

router = APIRouter()

@router.get("/periods")
async def get_periods():
    """Get available time periods for analytics"""
    return [
        {"value": "7d", "label": "Last 7 days"},
        {"value": "30d", "label": "Last 30 days"},
        {"value": "90d", "label": "Last 90 days"},
        {"value": "1y", "label": "Last year"}
    ]

@router.get("/stats")
async def get_stats(
    period: str = Query(default="30d"),
    analytics_service: AnalyticsService = Depends(get_analytics_service),
    user_id: str = Depends(get_current_user_id)
):
    """Get workflow execution statistics"""
    return analytics_service.get_stats_for_period(user_id, period)

@router.get("/execution-stats")
async def get_execution_stats(
    period: str = Query(default="30d"),
    analytics_service: AnalyticsService = Depends(get_analytics_service),
    user_id: str = Depends(get_current_user_id)
):
    """Get execution statistics over time"""
    return analytics_service.get_execution_stats(user_id, period)