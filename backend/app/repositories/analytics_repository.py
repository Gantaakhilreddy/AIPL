import uuid
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select, func, case, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.dashboard import UserStats
from app.models.mentor import ChatSession, ChatMessage
from app.models.progress import ProgressLog
from app.models.quiz import QuizAttempt
from app.models.roadmap import Roadmap, RoadmapWeek, RoadmapTask


class AnalyticsRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    # ------------------------------------------------------------------
    # 1. Overview
    # ------------------------------------------------------------------
    async def get_overview(self, user_id: uuid.UUID) -> dict:
        """Aggregate stats for the overview endpoint."""
        # User stats
        stmt = select(UserStats).where(UserStats.user_id == user_id)
        result = await self.db.execute(stmt)
        stats = result.scalar_one_or_none()

        # Total tasks completed / total
        completed_stmt = (
            select(func.count(ProgressLog.id))
            .where(
                ProgressLog.user_id == user_id,
                ProgressLog.action == "completed",
            )
        )
        completed_result = await self.db.execute(completed_stmt)
        tasks_completed = completed_result.scalar() or 0

        # Total tasks across all user roadmaps
        total_tasks_stmt = (
            select(func.count(RoadmapTask.id))
            .join(RoadmapWeek, RoadmapTask.week_id == RoadmapWeek.id)
            .join(Roadmap, RoadmapWeek.roadmap_id == Roadmap.id)
            .where(Roadmap.user_id == user_id)
        )
        total_result = await self.db.execute(total_tasks_stmt)
        tasks_total = total_result.scalar() or 0

        # Roadmaps created
        roadmaps_stmt = (
            select(func.count(Roadmap.id))
            .where(Roadmap.user_id == user_id)
        )
        roadmaps_result = await self.db.execute(roadmaps_stmt)
        roadmaps_created = roadmaps_result.scalar() or 0

        # Mentor sessions
        sessions_stmt = (
            select(func.count(ChatSession.id))
            .where(ChatSession.user_id == user_id)
        )
        sessions_result = await self.db.execute(sessions_stmt)
        mentor_sessions = sessions_result.scalar() or 0

        # Quiz attempts
        quiz_stmt = (
            select(func.count(QuizAttempt.id))
            .where(QuizAttempt.user_id == user_id)
        )
        quiz_result = await self.db.execute(quiz_stmt)
        quizzes_taken = quiz_result.scalar() or 0

        return {
            "total_learning_hours": stats.total_learning_hours if stats else 0.0,
            "total_xp": stats.xp if stats else 0,
            "level": stats.level if stats else 1,
            "current_streak": stats.current_streak if stats else 0,
            "longest_streak": stats.longest_streak if stats else 0,
            "tasks_completed": tasks_completed,
            "tasks_total": tasks_total,
            "roadmaps_created": roadmaps_created,
            "mentor_sessions": mentor_sessions,
            "total_quizzes_taken": quizzes_taken,
        }

    # ------------------------------------------------------------------
    # 2. Weekly Progress
    # ------------------------------------------------------------------
    async def get_weekly_progress(
        self, user_id: uuid.UUID, weeks: int = 1,
    ) -> list[dict]:
        """Daily progress breakdown for the last N weeks."""
        today = date.today()
        start_date = today - timedelta(days=weeks * 7 - 1)

        days = []
        for i in range((today - start_date).days + 1):
            d = start_date + timedelta(days=i)
            start_dt = datetime(d.year, d.month, d.day, tzinfo=timezone.utc)
            end_dt = start_dt + timedelta(days=1)

            # Tasks completed this day
            tasks_stmt = (
                select(func.count(ProgressLog.id))
                .where(
                    ProgressLog.user_id == user_id,
                    ProgressLog.action == "completed",
                    ProgressLog.created_at >= start_dt,
                    ProgressLog.created_at < end_dt,
                )
            )
            tasks_result = await self.db.execute(tasks_stmt)
            tasks_completed = tasks_result.scalar() or 0

            # XP earned this day
            xp_stmt = (
                select(func.coalesce(func.sum(ProgressLog.xp_earned), 0))
                .where(
                    ProgressLog.user_id == user_id,
                    ProgressLog.action == "completed",
                    ProgressLog.created_at >= start_dt,
                    ProgressLog.created_at < end_dt,
                )
            )
            xp_result = await self.db.execute(xp_stmt)
            xp_earned = xp_result.scalar() or 0

            hours = round(tasks_completed * 1.5, 1)

            days.append({
                "date": d,
                "day": d.strftime("%a"),
                "tasks_completed": tasks_completed,
                "xp_earned": xp_earned,
                "hours": hours,
            })

        return days

    # ------------------------------------------------------------------
    # 3. Topic Mastery
    # ------------------------------------------------------------------
    async def get_topic_mastery(self, user_id: uuid.UUID) -> dict | None:
        """Completion % per week/theme from the active roadmap."""
        stmt = (
            select(Roadmap)
            .options(
                selectinload(Roadmap.weeks).selectinload(RoadmapWeek.tasks)
            )
            .where(
                Roadmap.user_id == user_id,
                Roadmap.is_active.is_(True),
            )
            .order_by(Roadmap.created_at.desc())
        )
        result = await self.db.execute(stmt)
        roadmap = result.scalars().first()
        if not roadmap:
            return None

        topics = []
        for week in roadmap.weeks:
            total = len(week.tasks)
            completed = sum(1 for t in week.tasks if t.is_completed)
            pct = (completed / total * 100) if total > 0 else 0.0
            topics.append({
                "week_number": week.week_number,
                "theme": week.theme,
                "total_tasks": total,
                "completed_tasks": completed,
                "completion_percentage": round(pct, 1),
            })

        return {
            "roadmap_title": roadmap.title,
            "topics": topics,
        }

    # ------------------------------------------------------------------
    # 4. Time Spent
    # ------------------------------------------------------------------
    async def get_time_spent(self, user_id: uuid.UUID) -> dict:
        """Hours and tasks grouped by task_type."""
        stmt = (
            select(
                RoadmapTask.task_type,
                func.count(RoadmapTask.id).label("tasks_completed"),
                func.coalesce(
                    func.sum(RoadmapTask.estimated_hours), 0
                ).label("estimated_hours"),
            )
            .join(RoadmapWeek, RoadmapTask.week_id == RoadmapWeek.id)
            .join(Roadmap, RoadmapWeek.roadmap_id == Roadmap.id)
            .where(
                Roadmap.user_id == user_id,
                RoadmapTask.is_completed.is_(True),
            )
            .group_by(RoadmapTask.task_type)
        )
        result = await self.db.execute(stmt)
        rows = result.all()

        breakdown = []
        total_hours = 0.0
        total_tasks = 0
        for task_type, count, hours in rows:
            h = float(hours)
            breakdown.append({
                "task_type": task_type,
                "tasks_completed": count,
                "estimated_hours": round(h, 1),
                "hours": round(h, 1),
            })
            total_hours += h
            total_tasks += count

        # Compute percentages
        for b in breakdown:
            b["percentage"] = round(
                (b["hours"] / total_hours * 100) if total_hours > 0 else 0, 1
            )

        return {
            "breakdown": breakdown,
            "total_hours": round(total_hours, 1),
            "total_tasks": total_tasks,
        }

    # ------------------------------------------------------------------
    # 5. Consistency
    # ------------------------------------------------------------------
    async def get_consistency(
        self, user_id: uuid.UUID, days: int = 30,
    ) -> dict:
        """Consistency score and active-day heatmap data."""
        today = date.today()
        start_date = today - timedelta(days=days - 1)
        start_dt = datetime(
            start_date.year, start_date.month, start_date.day,
            tzinfo=timezone.utc,
        )

        # Get user stats for streak info
        stats_stmt = select(UserStats).where(UserStats.user_id == user_id)
        stats_result = await self.db.execute(stats_stmt)
        stats = stats_result.scalar_one_or_none()

        # Aggregate by date
        stmt = (
            select(
                func.date_trunc("day", ProgressLog.created_at).label("day"),
                func.count(ProgressLog.id).label("tasks_completed"),
                func.coalesce(
                    func.sum(ProgressLog.xp_earned), 0
                ).label("xp_earned"),
            )
            .where(
                ProgressLog.user_id == user_id,
                ProgressLog.action == "completed",
                ProgressLog.created_at >= start_dt,
            )
            .group_by(func.date_trunc("day", ProgressLog.created_at))
            .order_by(func.date_trunc("day", ProgressLog.created_at))
        )
        result = await self.db.execute(stmt)
        rows = result.all()

        active_days_data = []
        for day_dt, tasks, xp in rows:
            d = day_dt.date() if hasattr(day_dt, "date") else day_dt
            active_days_data.append({
                "date": d,
                "tasks_completed": tasks,
                "xp_earned": xp,
            })

        active_count = len(active_days_data)
        consistency_score = round(
            (active_count / days * 100) if days > 0 else 0, 1,
        )

        return {
            "consistency_score": consistency_score,
            "active_days_last_30": active_count,
            "total_days_tracked": days,
            "current_streak": stats.current_streak if stats else 0,
            "longest_streak": stats.longest_streak if stats else 0,
            "active_days": active_days_data,
        }

    # ------------------------------------------------------------------
    # 6. Activity Log
    # ------------------------------------------------------------------
    async def get_activity_log(
        self,
        user_id: uuid.UUID,
        limit: int = 30,
        offset: int = 0,
    ) -> dict:
        """Combined activity feed from progress logs and chat messages."""

        # Progress log activities
        progress_stmt = (
            select(
                ProgressLog.action,
                ProgressLog.xp_earned,
                ProgressLog.created_at,
                RoadmapTask.title.label("task_title"),
                RoadmapTask.task_type,
            )
            .join(RoadmapTask, ProgressLog.task_id == RoadmapTask.id)
            .where(ProgressLog.user_id == user_id)
            .order_by(ProgressLog.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        progress_result = await self.db.execute(progress_stmt)
        progress_rows = progress_result.all()

        activities = []
        for action, xp, created_at, title, task_type in progress_rows:
            act_type = (
                "task_completed" if action == "completed"
                else "task_uncompleted"
            )
            activities.append({
                "type": act_type,
                "title": title,
                "detail": f"{task_type} task",
                "xp": xp,
                "created_at": created_at,
            })

        # Total count for pagination
        count_stmt = (
            select(func.count(ProgressLog.id))
            .where(ProgressLog.user_id == user_id)
        )
        count_result = await self.db.execute(count_stmt)
        total = count_result.scalar() or 0

        # Sort by created_at descending
        activities.sort(key=lambda x: x["created_at"], reverse=True)

        return {
            "activities": activities[:limit],
            "total": total,
        }
