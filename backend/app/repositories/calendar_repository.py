import uuid
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.roadmap import Roadmap, RoadmapWeek, RoadmapTask
from app.models.quiz import QuizAttempt


class CalendarRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_active_roadmap(self, user_id: uuid.UUID) -> Roadmap | None:
        """Get user's active roadmap with weeks and tasks."""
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
        return result.scalars().first()

    async def get_tasks_for_date_range(
        self,
        user_id: uuid.UUID,
        start_date: date,
        end_date: date,
    ) -> list[dict]:
        """Get tasks scheduled within a date range based on roadmap structure."""
        roadmap = await self.get_active_roadmap(user_id)
        if not roadmap:
            return []

        events = []
        roadmap_start = roadmap.created_at.date()

        for week in roadmap.weeks:
            for task in week.tasks:
                # Calculate task date: roadmap_start + (week-1)*7 + (day-1)
                task_date = roadmap_start + timedelta(
                    days=(week.week_number - 1) * 7 + (task.day_number - 1)
                )

                if start_date <= task_date <= end_date:
                    events.append({
                        "id": task.id,
                        "title": task.title,
                        "description": task.description,
                        "event_type": task.task_type,
                        "date": task_date,
                        "time": None,
                        "is_completed": task.is_completed,
                        "roadmap_id": roadmap.id,
                        "task_id": task.id,
                    })

        return events

    async def get_milestones(self, user_id: uuid.UUID) -> dict | None:
        """Get milestones from the active roadmap (one per week)."""
        roadmap = await self.get_active_roadmap(user_id)
        if not roadmap:
            return None

        roadmap_start = roadmap.created_at.date()
        milestones = []

        for week in roadmap.weeks:
            total_tasks = len(week.tasks)
            completed = sum(1 for t in week.tasks if t.is_completed)
            pct = (completed / total_tasks * 100) if total_tasks > 0 else 0

            # Week target date = roadmap_start + week_number * 7
            target = roadmap_start + timedelta(days=week.week_number * 7)

            milestones.append({
                "week_number": week.week_number,
                "theme": week.theme,
                "target_date": target,
                "is_completed": completed == total_tasks and total_tasks > 0,
                "tasks_total": total_tasks,
                "tasks_completed": completed,
                "completion_percentage": round(pct, 1),
            })

        return {
            "roadmap_title": roadmap.title,
            "milestones": milestones,
        }

    async def get_reminders(self, user_id: uuid.UUID) -> list[dict]:
        """Generate reminders for upcoming tasks and overdue items."""
        roadmap = await self.get_active_roadmap(user_id)
        if not roadmap:
            return []

        today = date.today()
        roadmap_start = roadmap.created_at.date()
        reminders = []

        for week in roadmap.weeks:
            for task in week.tasks:
                if task.is_completed:
                    continue

                task_date = roadmap_start + timedelta(
                    days=(week.week_number - 1) * 7 + (task.day_number - 1)
                )

                # Overdue tasks
                if task_date < today:
                    reminders.append({
                        "type": "task",
                        "title": f"Overdue: {task.title}",
                        "description": f"Was due on {task_date.isoformat()}",
                        "due_date": task_date,
                        "priority": "high",
                    })
                # Tasks due today or tomorrow
                elif task_date <= today + timedelta(days=1):
                    reminders.append({
                        "type": "task",
                        "title": task.title,
                        "description": f"Due {task_date.isoformat()}",
                        "due_date": task_date,
                        "priority": "high" if task_date == today else "normal",
                    })
                # Tasks due in the next 3 days
                elif task_date <= today + timedelta(days=3):
                    reminders.append({
                        "type": "task",
                        "title": task.title,
                        "description": f"Coming up on {task_date.isoformat()}",
                        "due_date": task_date,
                        "priority": "normal",
                    })

            # Revision reminder: if a week is past its target date
            # and has revision_notes
            if week.revision_notes:
                week_end = roadmap_start + timedelta(
                    days=week.week_number * 7
                )
                review_date = week_end + timedelta(days=3)
                if today >= week_end and not all(
                    t.is_completed for t in week.tasks
                ):
                    reminders.append({
                        "type": "revision",
                        "title": f"Review: {week.theme}",
                        "description": week.revision_notes[:200],
                        "due_date": review_date,
                        "priority": "normal",
                    })

        # Quiz reminder: if no quiz taken in last 7 days
        last_quiz_stmt = (
            select(QuizAttempt.completed_at)
            .where(QuizAttempt.user_id == user_id)
            .order_by(QuizAttempt.completed_at.desc())
            .limit(1)
        )
        result = await self.db.execute(last_quiz_stmt)
        last_quiz = result.scalar_one_or_none()

        if last_quiz is None or (
            datetime.now(timezone.utc) - last_quiz
        ).days >= 7:
            reminders.append({
                "type": "quiz",
                "title": "Time for a quiz!",
                "description": "Test your knowledge with a quiz to reinforce learning",
                "due_date": today,
                "priority": "low",
            })

        # Sort by priority then date
        priority_order = {"high": 0, "normal": 1, "low": 2}
        reminders.sort(
            key=lambda r: (priority_order.get(r["priority"], 1), r["due_date"])
        )

        return reminders
