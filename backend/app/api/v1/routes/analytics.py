from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.repositories.analytics_repository import AnalyticsRepository
from app.services.analytics_service import AnalyticsService
from app.utils.response import success_response
from app.api.v1.deps import get_current_user

router = APIRouter(prefix="/analytics", tags=["Analytics"])


def get_analytics_service(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AnalyticsService:
    return AnalyticsService(AnalyticsRepository(db))


# ----------------------------
# 1. Overview
# ----------------------------
@router.get("/overview")
async def get_overview(
    current_user=Depends(get_current_user),
    service: Annotated[AnalyticsService, Depends(get_analytics_service)] = None,
):
    overview = await service.get_overview(current_user.id)
    return success_response(
        data=overview,
        message="Analytics overview fetched successfully",
    )


# ----------------------------
# 2. Weekly Progress
# ----------------------------
@router.get("/weekly-progress")
async def get_weekly_progress(
    current_user=Depends(get_current_user),
    service: Annotated[AnalyticsService, Depends(get_analytics_service)] = None,
    weeks: int = Query(default=1, ge=1, le=12),
):
    progress = await service.get_weekly_progress(current_user.id, weeks)
    return success_response(
        data=progress,
        message="Weekly progress fetched successfully",
    )


# ----------------------------
# 3. Topic Mastery
# ----------------------------
@router.get("/topic-mastery")
async def get_topic_mastery(
    current_user=Depends(get_current_user),
    service: Annotated[AnalyticsService, Depends(get_analytics_service)] = None,
):
    mastery = await service.get_topic_mastery(current_user.id)
    return success_response(
        data=mastery,
        message="Topic mastery fetched successfully",
    )


# ----------------------------
# 4. Time Spent
# ----------------------------
@router.get("/time-spent")
async def get_time_spent(
    current_user=Depends(get_current_user),
    service: Annotated[AnalyticsService, Depends(get_analytics_service)] = None,
):
    time_data = await service.get_time_spent(current_user.id)
    return success_response(
        data=time_data,
        message="Time spent analytics fetched successfully",
    )


# ----------------------------
# 5. Consistency
# ----------------------------
@router.get("/consistency")
async def get_consistency(
    current_user=Depends(get_current_user),
    service: Annotated[AnalyticsService, Depends(get_analytics_service)] = None,
    days: int = Query(default=30, ge=7, le=365),
):
    consistency = await service.get_consistency(current_user.id, days)
    return success_response(
        data=consistency,
        message="Consistency analytics fetched successfully",
    )


# ----------------------------
# 6. Activity Log
# ----------------------------
@router.get("/activity-log")
async def get_activity_log(
    current_user=Depends(get_current_user),
    service: Annotated[AnalyticsService, Depends(get_analytics_service)] = None,
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    log = await service.get_activity_log(current_user.id, limit, offset)
    return success_response(
        data=log,
        message="Activity log fetched successfully",
    )
