import uuid
from datetime import date, datetime, timezone

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.progress import ProgressLog
from app.models.roadmap import Roadmap, RoadmapWeek, RoadmapTask
from app.models.dashboard import UserStats


class ProgressRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_task_by_id(self, task_id: uuid.UUID) -> RoadmapTask | None:
        """Fetch a task with its week and roadmap eagerly loaded."""
        stmt = (
            select(RoadmapTask)
            .options(
                selectinload(RoadmapTask.week).selectinload(RoadmapWeek.roadmap)
            )
            .where(RoadmapTask.id == task_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def toggle_task_completion(
        self, task: RoadmapTask, is_completed: bool
    ) -> None:
        """Update task completion status and timestamp."""
        task.is_completed = is_completed
        task.completed_at = (
            datetime.now(timezone.utc) if is_completed else None
        )
        await self.db.flush()

    async def log_progress(
        self,
        user_id: uuid.UUID,
        task_id: uuid.UUID,
        action: str,
        xp_earned: int,
    ) -> ProgressLog:
        """Insert a progress log entry."""
        log = ProgressLog(
            user_id=user_id,
            task_id=task_id,
            action=action,
            xp_earned=xp_earned,
        )
        self.db.add(log)
        await self.db.flush()
        return log

    async def get_or_create_user_stats(
        self, user_id: uuid.UUID
    ) -> UserStats:
        """Get user stats, creating if necessary."""
        stmt = select(UserStats).where(UserStats.user_id == user_id)
        result = await self.db.execute(stmt)
        stats = result.scalar_one_or_none()
        if not stats:
            stats = UserStats(user_id=user_id)
            self.db.add(stats)
            await self.db.flush()
        return stats

    async def update_user_stats(
        self,
        user_id: uuid.UUID,
        xp_delta: int,
        hours_delta: float,
    ) -> UserStats:
        """Update XP, learning hours, and streak for the user."""
        stats = await self.get_or_create_user_stats(user_id)
        today = date.today()

        # Update XP (don't go below 0)
        stats.xp = max(0, stats.xp + xp_delta)

        # Update learning hours (don't go below 0)
        stats.total_learning_hours = max(
            0.0, stats.total_learning_hours + hours_delta
        )

        # Update level (every 100 XP = 1 level, minimum level 1)
        stats.level = max(1, stats.xp // 100 + 1)

        # --- Streak logic ---
        # First: check if streak should be reset due to missed days
        if stats.last_active_date and stats.last_active_date < today:
            gap = (today - stats.last_active_date).days
            if gap > 1:
                # Missed at least one day — reset streak
                stats.current_streak = 0

        # Then: update streak on task completion
        if xp_delta > 0:
            if stats.last_active_date is None:
                # First ever activity
                stats.current_streak = 1
            elif stats.last_active_date == today:
                # Already active today — no change to streak
                # But ensure streak is at least 1 for today
                if stats.current_streak == 0:
                    stats.current_streak = 1
            elif (today - stats.last_active_date).days == 1:
                # Consecutive day — extend streak
                stats.current_streak += 1
            else:
                # Gap already handled above, start new streak
                stats.current_streak = 1

            stats.last_active_date = today
            stats.longest_streak = max(
                stats.longest_streak, stats.current_streak
            )

        await self.db.flush()
        return stats

    async def get_roadmap_progress(
        self, roadmap_id: uuid.UUID
    ) -> dict | None:
        """Get completion stats for a specific roadmap."""
        stmt = (
            select(Roadmap)
            .options(
                selectinload(Roadmap.weeks).selectinload(RoadmapWeek.tasks)
            )
            .where(Roadmap.id == roadmap_id)
        )
        result = await self.db.execute(stmt)
        roadmap = result.scalar_one_or_none()
        if not roadmap:
            return None

        total_tasks = 0
        completed_tasks = 0
        total_xp = 0

        for week in roadmap.weeks:
            for task in week.tasks:
                total_tasks += 1
                if task.is_completed:
                    completed_tasks += 1

        # Sum XP from progress logs for this roadmap's tasks
        task_ids = [
            task.id
            for week in roadmap.weeks
            for task in week.tasks
        ]
        if task_ids:
            stmt_xp = (
                select(func.coalesce(func.sum(ProgressLog.xp_earned), 0))
                .where(ProgressLog.task_id.in_(task_ids))
            )
            result_xp = await self.db.execute(stmt_xp)
            total_xp = result_xp.scalar() or 0

        completion_pct = (
            (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0.0
        )

        return {
            "roadmap_id": roadmap.id,
            "title": roadmap.title,
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "completion_percentage": round(completion_pct, 1),
            "total_xp_earned": total_xp,
        }

    async def get_progress_history(
        self,
        user_id: uuid.UUID,
        limit: int = 20,
    ) -> list[dict]:
        """Fetch recent progress log entries with task titles."""
        stmt = (
            select(ProgressLog, RoadmapTask.title)
            .join(RoadmapTask, ProgressLog.task_id == RoadmapTask.id)
            .where(ProgressLog.user_id == user_id)
            .order_by(ProgressLog.created_at.desc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        rows = result.all()

        return [
            {
                "task_title": task_title,
                "action": log.action,
                "xp_earned": log.xp_earned,
                "created_at": log.created_at,
            }
            for log, task_title in rows
        ]

    async def commit(self) -> None:
        """Commit the current transaction."""
        await self.db.commit()

    async def verify_task_ownership(
        self,
        task: RoadmapTask,
        user_id: uuid.UUID,
    ) -> bool:
        """Verify that the task belongs to a roadmap owned by the user."""
        roadmap = task.week.roadmap
        return str(roadmap.user_id) == str(user_id)
