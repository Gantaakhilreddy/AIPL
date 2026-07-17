import uuid
from datetime import datetime, timezone

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models.roadmap import Roadmap, RoadmapWeek, RoadmapTask


class RoadmapRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_roadmap(self, user_id: uuid.UUID, data, ai_output) -> Roadmap:
        roadmap = Roadmap(
            user_id=user_id,
            title=ai_output.title,
            goal=data.goal,
            skill_level=data.skill_level,
            available_hours_per_week=data.available_hours_per_week,
            target_date=data.target_date,
            learning_style=data.learning_style,
            raw_ai_response=ai_output.model_dump(mode="json"),
        )
        self.db.add(roadmap)
        await self.db.flush()

        for week in ai_output.weeks:
            week_row = RoadmapWeek(
                roadmap_id=roadmap.id,
                week_number=week.week_number,
                theme=week.theme,
                revision_notes=week.revision_notes,
            )
            self.db.add(week_row)
            await self.db.flush()

            for task in week.tasks:
                task_row = RoadmapTask(
                    week_id=week_row.id,
                    day_number=task.day_number,
                    title=task.title,
                    description=task.description,
                    task_type=task.task_type,
                    estimated_hours=task.estimated_hours,
                    difficulty=task.difficulty,
                    learning_objectives=task.learning_objectives,
                    prerequisites=task.prerequisites,
                    expected_outcomes=task.expected_outcomes,
                    notes=task.notes,
                    resources=[r.model_dump() for r in task.resources],
                )
                self.db.add(task_row)

        await self.db.commit()
        return await self.get_by_id(roadmap.id)

    async def get_task_with_context(self, task_id: uuid.UUID) -> RoadmapTask | None:
        """Get a task with its week and roadmap eagerly loaded."""
        stmt = (
            select(RoadmapTask)
            .options(
                selectinload(RoadmapTask.week).selectinload(RoadmapWeek.roadmap)
            )
            .where(RoadmapTask.id == task_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id(self, roadmap_id: uuid.UUID) -> Roadmap | None:
        stmt = (
            select(Roadmap)
            .options(selectinload(Roadmap.weeks).selectinload(RoadmapWeek.tasks))
            .where(Roadmap.id == roadmap_id, Roadmap.deleted_at.is_(None))
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_active_for_user(self, user_id: uuid.UUID) -> Roadmap | None:
        stmt = (
            select(Roadmap)
            .options(selectinload(Roadmap.weeks).selectinload(RoadmapWeek.tasks))
            .where(
                Roadmap.user_id == user_id,
                Roadmap.is_active == True,
                Roadmap.deleted_at.is_(None),
            )
            .order_by(Roadmap.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def deactivate_existing(self, user_id: uuid.UUID):
        stmt = select(Roadmap).where(
            Roadmap.user_id == user_id,
            Roadmap.is_active == True,
        )
        result = await self.db.execute(stmt)
        for r in result.scalars().all():
            r.is_active = False
        await self.db.commit()

    # ------------------------------------------------------------------
    # Multi-Roadmap CRUD
    # ------------------------------------------------------------------
    async def list_roadmaps(
        self,
        user_id: uuid.UUID,
        status: str | None = None,
        sort: str = "newest",
        limit: int = 20,
        offset: int = 0,
    ) -> dict:
        """List all user roadmaps with filtering and sorting."""
        base = select(Roadmap).where(
            Roadmap.user_id == user_id,
            Roadmap.deleted_at.is_(None),
        )

        if status == "active":
            base = base.where(Roadmap.is_active.is_(True))
        elif status == "archived":
            base = base.where(Roadmap.is_archived.is_(True))
        elif status == "favorite":
            base = base.where(Roadmap.is_favorite.is_(True))

        if sort == "oldest":
            base = base.order_by(Roadmap.created_at.asc())
        elif sort == "alphabetical":
            base = base.order_by(Roadmap.title.asc())
        else:
            base = base.order_by(Roadmap.created_at.desc())

        # Count total
        count_stmt = select(func.count()).select_from(base.subquery())
        count_result = await self.db.execute(count_stmt)
        total = count_result.scalar() or 0

        # Fetch page
        stmt = (
            base
            .options(selectinload(Roadmap.weeks).selectinload(RoadmapWeek.tasks))
            .limit(limit)
            .offset(offset)
        )
        result = await self.db.execute(stmt)
        roadmaps = list(result.scalars().all())

        items = []
        for rm in roadmaps:
            total_tasks = sum(len(w.tasks) for w in rm.weeks)
            completed = sum(1 for w in rm.weeks for t in w.tasks if t.is_completed)
            pct = (completed / total_tasks * 100) if total_tasks > 0 else 0

            items.append({
                "id": str(rm.id),
                "title": rm.title,
                "goal": rm.goal,
                "skill_level": rm.skill_level,
                "is_active": rm.is_active,
                "is_archived": rm.is_archived,
                "is_favorite": rm.is_favorite,
                "total_weeks": len(rm.weeks),
                "total_tasks": total_tasks,
                "tasks_completed": completed,
                "progress": round(pct, 1),
                "created_at": rm.created_at.isoformat() if rm.created_at else "",
            })

        return {"items": items, "total": total}

    async def soft_delete(self, roadmap_id: uuid.UUID, user_id: uuid.UUID):
        rm = await self._get_owned(roadmap_id, user_id)
        rm.deleted_at = datetime.now(timezone.utc)
        rm.is_active = False
        await self.db.commit()

    async def update_roadmap(
        self, roadmap_id: uuid.UUID, user_id: uuid.UUID, updates: dict,
    ) -> Roadmap:
        rm = await self._get_owned(roadmap_id, user_id)
        if "title" in updates:
            rm.title = updates["title"]
        if "is_archived" in updates:
            rm.is_archived = updates["is_archived"]
            if updates["is_archived"]:
                rm.is_active = False
        if "is_favorite" in updates:
            rm.is_favorite = updates["is_favorite"]
        if "is_active" in updates:
            if updates["is_active"]:
                await self.deactivate_existing(user_id)
            rm.is_active = updates["is_active"]
        await self.db.commit()
        return await self.get_by_id(roadmap_id)

    async def duplicate_roadmap(
        self, roadmap_id: uuid.UUID, user_id: uuid.UUID,
    ) -> Roadmap:
        original = await self._get_owned(roadmap_id, user_id)

        new_rm = Roadmap(
            user_id=user_id,
            title=f"{original.title} (Copy)",
            goal=original.goal,
            skill_level=original.skill_level,
            available_hours_per_week=original.available_hours_per_week,
            target_date=original.target_date,
            learning_style=original.learning_style,
            raw_ai_response=original.raw_ai_response,
            is_active=False,
        )
        self.db.add(new_rm)
        await self.db.flush()

        for week in original.weeks:
            new_week = RoadmapWeek(
                roadmap_id=new_rm.id,
                week_number=week.week_number,
                theme=week.theme,
                revision_notes=week.revision_notes,
            )
            self.db.add(new_week)
            await self.db.flush()

            for task in week.tasks:
                new_task = RoadmapTask(
                    week_id=new_week.id,
                    day_number=task.day_number,
                    title=task.title,
                    description=task.description,
                    task_type=task.task_type,
                    estimated_hours=task.estimated_hours,
                    resources=task.resources,
                )
                self.db.add(new_task)

        await self.db.commit()
        return await self.get_by_id(new_rm.id)

    async def _get_owned(self, roadmap_id: uuid.UUID, user_id: uuid.UUID) -> Roadmap:
        from app.core.exceptions import AppException
        rm = await self.get_by_id(roadmap_id)
        if not rm:
            raise AppException("Roadmap not found", status_code=404)
        if str(rm.user_id) != str(user_id):
            raise AppException("You do not own this roadmap", status_code=403)
        return rm