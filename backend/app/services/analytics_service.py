import uuid

from app.core.exceptions import AppException
from app.core.logging import logger
from app.repositories.analytics_repository import AnalyticsRepository
from app.schemas.analytics import (
    AnalyticsOverview,
    WeeklyProgressResponse,
    DailyProgressItem,
    TopicMasteryResponse,
    TopicMasteryItem,
    TimeSpentResponse,
    TimeSpentByTypeItem,
    ConsistencyResponse,
    ActiveDayItem,
    ActivityLogResponse,
    ActivityLogItem,
)


class AnalyticsService:
    def __init__(self, repo: AnalyticsRepository):
        self.repo = repo

    async def get_overview(self, user_id: uuid.UUID) -> AnalyticsOverview:
        try:
            data = await self.repo.get_overview(user_id)
            return AnalyticsOverview(**data)
        except Exception as e:
            logger.exception(f"Analytics overview failed for {user_id}")
            raise AppException(
                f"Failed to get analytics overview: {e}", status_code=500,
            )

    async def get_weekly_progress(
        self, user_id: uuid.UUID, weeks: int = 1,
    ) -> WeeklyProgressResponse:
        try:
            weeks = max(1, min(weeks, 12))
            days = await self.repo.get_weekly_progress(user_id, weeks)
            items = [DailyProgressItem(**d) for d in days]
            return WeeklyProgressResponse(
                days=items,
                total_tasks=sum(d["tasks_completed"] for d in days),
                total_xp=sum(d["xp_earned"] for d in days),
                total_hours=round(sum(d["hours"] for d in days), 1),
            )
        except Exception as e:
            logger.exception(f"Weekly progress failed for {user_id}")
            raise AppException(
                f"Failed to get weekly progress: {e}", status_code=500,
            )

    async def get_topic_mastery(
        self, user_id: uuid.UUID,
    ) -> TopicMasteryResponse:
        try:
            data = await self.repo.get_topic_mastery(user_id)
            if not data:
                return TopicMasteryResponse(
                    roadmap_title=None, topics=[],
                )
            return TopicMasteryResponse(
                roadmap_title=data["roadmap_title"],
                topics=[TopicMasteryItem(**t) for t in data["topics"]],
            )
        except Exception as e:
            logger.exception(f"Topic mastery failed for {user_id}")
            raise AppException(
                f"Failed to get topic mastery: {e}", status_code=500,
            )

    async def get_time_spent(
        self, user_id: uuid.UUID,
    ) -> TimeSpentResponse:
        try:
            data = await self.repo.get_time_spent(user_id)
            return TimeSpentResponse(
                breakdown=[TimeSpentByTypeItem(**b) for b in data["breakdown"]],
                total_hours=data["total_hours"],
                total_tasks=data["total_tasks"],
            )
        except Exception as e:
            logger.exception(f"Time spent failed for {user_id}")
            raise AppException(
                f"Failed to get time spent: {e}", status_code=500,
            )

    async def get_consistency(
        self, user_id: uuid.UUID, days: int = 30,
    ) -> ConsistencyResponse:
        try:
            days = max(7, min(days, 365))
            data = await self.repo.get_consistency(user_id, days)
            return ConsistencyResponse(
                consistency_score=data["consistency_score"],
                active_days_last_30=data["active_days_last_30"],
                total_days_tracked=data["total_days_tracked"],
                current_streak=data["current_streak"],
                longest_streak=data["longest_streak"],
                active_days=[ActiveDayItem(**a) for a in data["active_days"]],
            )
        except Exception as e:
            logger.exception(f"Consistency failed for {user_id}")
            raise AppException(
                f"Failed to get consistency: {e}", status_code=500,
            )

    async def get_activity_log(
        self, user_id: uuid.UUID, limit: int = 30, offset: int = 0,
    ) -> ActivityLogResponse:
        try:
            limit = max(1, min(limit, 100))
            offset = max(0, offset)
            data = await self.repo.get_activity_log(user_id, limit, offset)
            return ActivityLogResponse(
                activities=[ActivityLogItem(**a) for a in data["activities"]],
                total=data["total"],
            )
        except Exception as e:
            logger.exception(f"Activity log failed for {user_id}")
            raise AppException(
                f"Failed to get activity log: {e}", status_code=500,
            )
