import uuid
from datetime import datetime, timedelta, timezone, date

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.dashboard import UserStats, UserBadge, Badge
from app.models.mentor import ChatSession
from app.models.progress import ProgressLog
from app.models.quiz import QuizAttempt
from app.models.roadmap import Roadmap, RoadmapWeek, RoadmapTask


class DashboardRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_or_create_stats(self, user_id: uuid.UUID) -> UserStats:
        stmt = select(UserStats).where(UserStats.user_id == user_id)
        result = await self.db.execute(stmt)
        stats = result.scalar_one_or_none()
        if not stats:
            stats = UserStats(user_id=user_id)
            self.db.add(stats)
            await self.db.commit()
            await self.db.refresh(stats)
        else:
            # Validate streak on every dashboard load
            today = date.today()
            if (
                stats.last_active_date
                and stats.current_streak > 0
                and (today - stats.last_active_date).days > 1
            ):
                stats.current_streak = 0
                await self.db.commit()
                await self.db.refresh(stats)
        return stats

    async def get_badges(self, user_id: uuid.UUID) -> list[UserBadge]:
        stmt = (
            select(UserBadge)
            .options(selectinload(UserBadge.badge))
            .where(UserBadge.user_id == user_id)
            .order_by(UserBadge.earned_at.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_active_roadmap_stats(self, user_id: uuid.UUID) -> dict | None:
        """Get active roadmap title and task completion stats."""
        stmt = (
            select(Roadmap)
            .options(
                selectinload(Roadmap.weeks).selectinload(RoadmapWeek.tasks)
            )
            .where(Roadmap.user_id == user_id, Roadmap.is_active.is_(True))
            .order_by(Roadmap.created_at.desc())
        )
        result = await self.db.execute(stmt)
        roadmap = result.scalars().first()
        if not roadmap:
            return None

        total_tasks = 0
        completed_tasks = 0
        for week in roadmap.weeks:
            for task in week.tasks:
                total_tasks += 1
                if task.is_completed:
                    completed_tasks += 1

        completion_pct = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0.0

        return {
            "title": roadmap.title,
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "completion_percentage": round(completion_pct, 1),
        }

    async def get_today_tasks(self, user_id: uuid.UUID) -> list[dict]:
        """Get today's tasks from the active roadmap."""
        stmt = (
            select(Roadmap)
            .options(
                selectinload(Roadmap.weeks).selectinload(RoadmapWeek.tasks)
            )
            .where(Roadmap.user_id == user_id, Roadmap.is_active.is_(True))
            .order_by(Roadmap.created_at.desc())
        )
        result = await self.db.execute(stmt)
        roadmap = result.scalars().first()
        if not roadmap:
            return []

        today = date.today()
        created = roadmap.created_at
        if hasattr(created, 'date'):
            created_date = created.date()
        else:
            created_date = created
        days_elapsed = (today - created_date).days
        current_week_num = (days_elapsed // 7) + 1
        current_day_num = (days_elapsed % 7) + 1

        tasks = []
        for week in roadmap.weeks:
            if week.week_number == current_week_num:
                for task in week.tasks:
                    if task.day_number == current_day_num:
                        tasks.append({
                            "id": str(task.id),
                            "title": task.title,
                            "is_completed": task.is_completed,
                        })
                break

        return tasks

    async def get_weekly_progress(self, user_id: uuid.UUID) -> list[dict]:
        """Get real weekly progress from progress logs."""
        today = date.today()
        days = []
        for i in range(6, -1, -1):
            d = today - timedelta(days=i)
            start_dt = datetime(d.year, d.month, d.day, tzinfo=timezone.utc)
            end_dt = start_dt + timedelta(days=1)

            stmt = (
                select(func.count(ProgressLog.id))
                .where(
                    ProgressLog.user_id == user_id,
                    ProgressLog.action == "completed",
                    ProgressLog.created_at >= start_dt,
                    ProgressLog.created_at < end_dt,
                )
            )
            result = await self.db.execute(stmt)
            tasks_completed = result.scalar() or 0

            estimated_hours = round(tasks_completed * 1.5, 1)

            days.append({
                "day": d.strftime("%a"),
                "hours": estimated_hours,
                "tasks_completed": tasks_completed,
            })
        return days

    # ------------------------------------------------------------------
    # New: Roadmap counts
    # ------------------------------------------------------------------
    async def get_roadmap_counts(self, user_id: uuid.UUID) -> dict:
        """Count total, active, and completed roadmaps."""
        total_stmt = (
            select(func.count(Roadmap.id))
            .where(Roadmap.user_id == user_id)
        )
        active_stmt = (
            select(func.count(Roadmap.id))
            .where(Roadmap.user_id == user_id, Roadmap.is_active.is_(True))
        )

        total_r = await self.db.execute(total_stmt)
        active_r = await self.db.execute(active_stmt)

        total = total_r.scalar() or 0
        active = active_r.scalar() or 0

        return {
            "total_roadmaps": total,
            "active_roadmaps": active,
            "completed_roadmaps": max(0, total - active),
        }

    # ------------------------------------------------------------------
    # New: Task counts across all roadmaps
    # ------------------------------------------------------------------
    async def get_task_counts(self, user_id: uuid.UUID) -> dict:
        total_stmt = (
            select(func.count(RoadmapTask.id))
            .join(RoadmapWeek, RoadmapTask.week_id == RoadmapWeek.id)
            .join(Roadmap, RoadmapWeek.roadmap_id == Roadmap.id)
            .where(Roadmap.user_id == user_id)
        )
        completed_stmt = (
            select(func.count(RoadmapTask.id))
            .join(RoadmapWeek, RoadmapTask.week_id == RoadmapWeek.id)
            .join(Roadmap, RoadmapWeek.roadmap_id == Roadmap.id)
            .where(Roadmap.user_id == user_id, RoadmapTask.is_completed.is_(True))
        )

        t_r = await self.db.execute(total_stmt)
        c_r = await self.db.execute(completed_stmt)

        return {
            "total_tasks": t_r.scalar() or 0,
            "tasks_completed": c_r.scalar() or 0,
        }

    # ------------------------------------------------------------------
    # New: Quiz stats
    # ------------------------------------------------------------------
    async def get_quiz_stats(self, user_id: uuid.UUID) -> dict:
        stmt = (
            select(
                func.count(QuizAttempt.id),
                func.coalesce(func.avg(QuizAttempt.score), 0),
                func.coalesce(func.avg(QuizAttempt.percentage), 0),
            )
            .where(QuizAttempt.user_id == user_id)
        )
        result = await self.db.execute(stmt)
        row = result.one()

        return {
            "total_quizzes": row[0] or 0,
            "average_quiz_score": round(float(row[1]), 1),
            "quiz_accuracy": round(float(row[2]), 1),
        }

    # ------------------------------------------------------------------
    # New: Mentor session count
    # ------------------------------------------------------------------
    async def get_mentor_count(self, user_id: uuid.UUID) -> int:
        stmt = (
            select(func.count(ChatSession.id))
            .where(ChatSession.user_id == user_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar() or 0

    # ------------------------------------------------------------------
    # New: Recent activities
    # ------------------------------------------------------------------
    async def get_recent_activities(
        self, user_id: uuid.UUID, limit: int = 5,
    ) -> list[dict]:
        stmt = (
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
        )
        result = await self.db.execute(stmt)

        activities = []
        for action, xp, created_at, title, task_type in result.all():
            activities.append({
                "type": "task_completed" if action == "completed" else "task_uncompleted",
                "title": title,
                "detail": f"{task_type} task",
                "xp": xp,
                "created_at": created_at.isoformat() if created_at else "",
            })
        return activities

    # ------------------------------------------------------------------
    # New: Recent quizzes
    # ------------------------------------------------------------------
    async def get_recent_quizzes(
        self, user_id: uuid.UUID, limit: int = 5,
    ) -> list[dict]:
        from app.models.quiz import Quiz as QuizModel
        stmt = (
            select(
                QuizAttempt.score,
                QuizAttempt.total,
                QuizAttempt.percentage,
                QuizAttempt.completed_at,
                QuizModel.title,
            )
            .join(QuizModel, QuizAttempt.quiz_id == QuizModel.id)
            .where(QuizAttempt.user_id == user_id)
            .order_by(QuizAttempt.completed_at.desc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        quizzes = []
        for score, total, percentage, completed_at, title in result.all():
            quizzes.append({
                "title": title or "Quiz",
                "score": score or 0,
                "total": total or 0,
                "percentage": float(percentage or 0),
                "completed_at": completed_at.isoformat() if completed_at else "",
            })
        return quizzes