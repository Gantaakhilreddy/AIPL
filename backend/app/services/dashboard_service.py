import uuid

from app.core.exceptions import AppException
from app.repositories.dashboard_repository import DashboardRepository
from app.schemas.dashboard import (
    DashboardSummary,
    BadgeItem,
    WeeklyProgressItem,
    TodayTaskItem,
    RecentActivityItem,
    RecentQuizItem,
)


class DashboardService:
    def __init__(self, repo: DashboardRepository):
        self.repo = repo

    async def get_summary(self, user_id: uuid.UUID) -> DashboardSummary:
        try:
            stats = await self.repo.get_or_create_stats(user_id)
            badges = await self.repo.get_badges(user_id)
            roadmap_stats = await self.repo.get_active_roadmap_stats(user_id)
            today_tasks_raw = await self.repo.get_today_tasks(user_id)
            weekly = await self.repo.get_weekly_progress(user_id)
            roadmap_counts = await self.repo.get_roadmap_counts(user_id)
            task_counts = await self.repo.get_task_counts(user_id)
            quiz_stats = await self.repo.get_quiz_stats(user_id)
            mentor_count = await self.repo.get_mentor_count(user_id)
            recent_activities = await self.repo.get_recent_activities(user_id)
            recent_quizzes = await self.repo.get_recent_quizzes(user_id)

            completion_percentage = 0.0
            current_roadmap_title = None
            if roadmap_stats:
                completion_percentage = roadmap_stats["completion_percentage"]
                current_roadmap_title = roadmap_stats["title"]

            return DashboardSummary(
                # Core stats
                total_learning_hours=stats.total_learning_hours,
                xp=stats.xp,
                level=stats.level,
                current_streak=stats.current_streak,
                longest_streak=stats.longest_streak,
                completion_percentage=completion_percentage,
                current_roadmap_title=current_roadmap_title,
                # Roadmap counts
                total_roadmaps=roadmap_counts["total_roadmaps"],
                active_roadmaps=roadmap_counts["active_roadmaps"],
                completed_roadmaps=roadmap_counts["completed_roadmaps"],
                # Task stats
                total_tasks=task_counts["total_tasks"],
                tasks_completed=task_counts["tasks_completed"],
                # Quiz stats
                total_quizzes=quiz_stats["total_quizzes"],
                quiz_accuracy=quiz_stats["quiz_accuracy"],
                average_quiz_score=quiz_stats["average_quiz_score"],
                # Mentor stats
                mentor_sessions=mentor_count,
                # Lists
                today_tasks=[
                    TodayTaskItem(**t) for t in today_tasks_raw
                ],
                badges=[
                    BadgeItem(
                        name=ub.badge.name,
                        description=ub.badge.description,
                        icon_url=ub.badge.icon_url,
                        earned_at=ub.earned_at.isoformat(),
                    )
                    for ub in badges
                ],
                weekly_progress=[WeeklyProgressItem(**w) for w in weekly],
                recent_activities=[
                    RecentActivityItem(**a) for a in recent_activities
                ],
                recent_quizzes=[
                    RecentQuizItem(**q) for q in recent_quizzes
                ],
            )
        except AppException:
            raise
        except Exception as e:
            raise AppException(
                f"Failed to fetch dashboard summary: {e}",
                status_code=500,
            )