import uuid
from datetime import date, timedelta

from app.core.exceptions import AppException
from app.core.logging import logger
from app.repositories.calendar_repository import CalendarRepository
from app.schemas.calendar import (
    CalendarEvent,
    DailyScheduleResponse,
    WeeklyScheduleResponse,
    MilestonesResponse,
    MilestoneItem,
    RemindersResponse,
    ReminderItem,
)


class CalendarService:
    def __init__(self, repo: CalendarRepository):
        self.repo = repo

    async def get_daily_schedule(
        self, user_id: uuid.UUID, target_date: date | None = None,
    ) -> DailyScheduleResponse:
        """Get events for a specific day."""
        try:
            d = target_date or date.today()
            events_data = await self.repo.get_tasks_for_date_range(
                user_id, d, d,
            )
            events = [CalendarEvent(**e) for e in events_data]
            completed = sum(1 for e in events if e.is_completed)

            return DailyScheduleResponse(
                date=d,
                events=events,
                total_events=len(events),
                completed_events=completed,
            )
        except Exception as e:
            logger.exception(f"Daily schedule failed for {user_id}")
            raise AppException(
                f"Failed to get daily schedule: {e}", status_code=500,
            )

    async def get_weekly_schedule(
        self, user_id: uuid.UUID, start_date: date | None = None,
    ) -> WeeklyScheduleResponse:
        """Get events for a full week."""
        try:
            start = start_date or date.today()
            # Align to Monday
            start = start - timedelta(days=start.weekday())
            end = start + timedelta(days=6)

            events_data = await self.repo.get_tasks_for_date_range(
                user_id, start, end,
            )

            # Group by date
            days_map: dict[date, list] = {}
            for d_offset in range(7):
                d = start + timedelta(days=d_offset)
                days_map[d] = []

            for e in events_data:
                if e["date"] in days_map:
                    days_map[e["date"]].append(CalendarEvent(**e))

            days = []
            for d in sorted(days_map.keys()):
                evts = days_map[d]
                days.append(DailyScheduleResponse(
                    date=d,
                    events=evts,
                    total_events=len(evts),
                    completed_events=sum(1 for e in evts if e.is_completed),
                ))

            return WeeklyScheduleResponse(
                start_date=start,
                end_date=end,
                days=days,
            )
        except Exception as e:
            logger.exception(f"Weekly schedule failed for {user_id}")
            raise AppException(
                f"Failed to get weekly schedule: {e}", status_code=500,
            )

    async def get_milestones(
        self, user_id: uuid.UUID,
    ) -> MilestonesResponse:
        """Get milestones from the active roadmap."""
        try:
            data = await self.repo.get_milestones(user_id)
            if not data:
                return MilestonesResponse(
                    roadmap_title=None, milestones=[],
                )
            return MilestonesResponse(
                roadmap_title=data["roadmap_title"],
                milestones=[MilestoneItem(**m) for m in data["milestones"]],
            )
        except Exception as e:
            logger.exception(f"Milestones failed for {user_id}")
            raise AppException(
                f"Failed to get milestones: {e}", status_code=500,
            )

    async def get_reminders(
        self, user_id: uuid.UUID,
    ) -> RemindersResponse:
        """Get smart reminders."""
        try:
            reminders_data = await self.repo.get_reminders(user_id)
            reminders = [ReminderItem(**r) for r in reminders_data]
            return RemindersResponse(
                reminders=reminders,
                total=len(reminders),
            )
        except Exception as e:
            logger.exception(f"Reminders failed for {user_id}")
            raise AppException(
                f"Failed to get reminders: {e}", status_code=500,
            )
