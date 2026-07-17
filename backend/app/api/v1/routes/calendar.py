from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.repositories.calendar_repository import CalendarRepository
from app.services.calendar_service import CalendarService
from app.utils.response import success_response
from app.api.v1.deps import get_current_user

router = APIRouter(prefix="/calendar", tags=["Calendar"])


def get_calendar_service(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> CalendarService:
    return CalendarService(CalendarRepository(db))


@router.get("/daily")
async def get_daily_schedule(
    current_user=Depends(get_current_user),
    service: Annotated[CalendarService, Depends(get_calendar_service)] = None,
    target_date: date | None = Query(default=None),
):
    schedule = await service.get_daily_schedule(current_user.id, target_date)
    return success_response(data=schedule, message="Daily schedule fetched")


@router.get("/weekly")
async def get_weekly_schedule(
    current_user=Depends(get_current_user),
    service: Annotated[CalendarService, Depends(get_calendar_service)] = None,
    start_date: date | None = Query(default=None),
):
    schedule = await service.get_weekly_schedule(current_user.id, start_date)
    return success_response(data=schedule, message="Weekly schedule fetched")


@router.get("/milestones")
async def get_milestones(
    current_user=Depends(get_current_user),
    service: Annotated[CalendarService, Depends(get_calendar_service)] = None,
):
    milestones = await service.get_milestones(current_user.id)
    return success_response(data=milestones, message="Milestones fetched")


@router.get("/reminders")
async def get_reminders(
    current_user=Depends(get_current_user),
    service: Annotated[CalendarService, Depends(get_calendar_service)] = None,
):
    reminders = await service.get_reminders(current_user.id)
    return success_response(data=reminders, message="Reminders fetched")
