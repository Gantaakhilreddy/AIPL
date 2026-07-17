import uuid

from app.core.ai_client import generate_complete_roadmap, generate_lesson_content
from app.core.exceptions import AppException
from app.core.logging import logger
from app.repositories.roadmap_repository import RoadmapRepository
from app.schemas.roadmap import (
    RoadmapGenerateRequest,
    LessonContentResponse,
    CodeExample,
    PracticeExercise,
    MiniProject,
)


class RoadmapService:
    def __init__(self, repo: RoadmapRepository):
        self.repo = repo

    async def generate_and_store(
        self, user_id: uuid.UUID, data: RoadmapGenerateRequest
    ):
        try:
            ai_output = await generate_complete_roadmap(data)
            await self.repo.deactivate_existing(user_id)
            roadmap = await self.repo.create_roadmap(user_id, data, ai_output)
            return roadmap
        except AppException:
            raise
        except Exception as e:
            logger.exception(f"Roadmap generation failed for user {user_id}")
            raise AppException(
                f"Failed to generate roadmap: {e}", status_code=502
            )

    async def get_active(self, user_id: uuid.UUID):
        try:
            return await self.repo.get_active_for_user(user_id)
        except Exception as e:
            logger.exception(f"Error fetching active roadmap for {user_id}")
            raise AppException(
                f"Failed to fetch active roadmap: {e}", status_code=500
            )

    async def get_by_id(self, roadmap_id: uuid.UUID):
        try:
            return await self.repo.get_by_id(roadmap_id)
        except Exception as e:
            logger.exception(f"Error fetching roadmap {roadmap_id}")
            raise AppException(
                f"Failed to fetch roadmap: {e}", status_code=500
            )

    async def list_roadmaps(
        self, user_id: uuid.UUID,
        status: str | None = None,
        sort: str = "newest",
        limit: int = 20,
        offset: int = 0,
    ) -> dict:
        try:
            return await self.repo.list_roadmaps(
                user_id, status, sort, limit, offset,
            )
        except Exception as e:
            logger.exception(f"Error listing roadmaps for {user_id}")
            raise AppException(
                f"Failed to list roadmaps: {e}", status_code=500,
            )

    async def delete_roadmap(
        self, user_id: uuid.UUID, roadmap_id: uuid.UUID,
    ):
        try:
            await self.repo.soft_delete(roadmap_id, user_id)
        except AppException:
            raise
        except Exception as e:
            logger.exception(f"Error deleting roadmap {roadmap_id}")
            raise AppException(
                f"Failed to delete roadmap: {e}", status_code=500,
            )

    async def update_roadmap(
        self, user_id: uuid.UUID, roadmap_id: uuid.UUID, updates: dict,
    ):
        try:
            return await self.repo.update_roadmap(roadmap_id, user_id, updates)
        except AppException:
            raise
        except Exception as e:
            logger.exception(f"Error updating roadmap {roadmap_id}")
            raise AppException(
                f"Failed to update roadmap: {e}", status_code=500,
            )

    async def duplicate_roadmap(
        self, user_id: uuid.UUID, roadmap_id: uuid.UUID,
    ):
        try:
            return await self.repo.duplicate_roadmap(roadmap_id, user_id)
        except AppException:
            raise
        except Exception as e:
            logger.exception(f"Error duplicating roadmap {roadmap_id}")
            raise AppException(
                f"Failed to duplicate roadmap: {e}", status_code=500,
            )

    async def get_or_generate_lesson(
        self, user_id: uuid.UUID, task_id: uuid.UUID,
    ) -> LessonContentResponse:
        """Get cached lesson or lazily generate one."""
        try:
            task = await self.repo.get_task_with_context(task_id)
            if not task:
                raise AppException("Task not found", status_code=404)

            # Verify ownership
            week = task.week
            roadmap = week.roadmap if week else None
            if not roadmap or str(roadmap.user_id) != str(user_id):
                raise AppException("You do not own this task", status_code=403)

            # Check cache
            if task.lesson_content:
                logger.info(f"Lesson cache hit for task {task_id}")
                return self._build_lesson_response(task, is_cached=True)

            # Generate lesson via AI
            logger.info(f"Generating lesson for task {task_id}: {task.title}")
            lesson = await generate_lesson_content(
                topic=task.title,
                description=task.description or "",
                skill_level=roadmap.skill_level,
                learning_style=roadmap.learning_style,
                roadmap_goal=roadmap.goal,
            )

            # Persist to DB
            task.lesson_content = lesson
            await self.repo.db.commit()

            logger.info(f"Lesson generated and cached for task {task_id}")
            return self._build_lesson_response(task, is_cached=False)

        except AppException:
            raise
        except Exception as e:
            logger.exception(f"Lesson generation failed for task {task_id}")
            raise AppException(
                f"Failed to generate lesson: {e}", status_code=502,
            )

    @staticmethod
    def _build_lesson_response(task, is_cached: bool) -> LessonContentResponse:
        lc = task.lesson_content or {}
        return LessonContentResponse(
            task_id=task.id,
            title=task.title,
            overview=lc.get("overview", ""),
            theory=lc.get("theory", ""),
            working_explanation=lc.get("working_explanation", ""),
            working_example=lc.get("working_example", ""),
            code_examples=[
                CodeExample(**ce) if isinstance(ce, dict) else CodeExample(code=str(ce))
                for ce in lc.get("code_examples", [])
            ],
            expected_output=lc.get("expected_output", ""),
            common_mistakes=lc.get("common_mistakes", []),
            best_practices=lc.get("best_practices", []),
            summary=lc.get("summary", "") if isinstance(lc.get("summary"), str)
                else "\n".join(lc.get("summary", [])),
            practice_exercises=[
                PracticeExercise(**ex) if isinstance(ex, dict) else PracticeExercise(title=str(ex))
                for ex in lc.get("practice_exercises", [])
            ],
            mini_project=MiniProject(**lc["mini_project"])
                if isinstance(lc.get("mini_project"), dict) else None,
            resources=task.resources or [],
            is_cached=is_cached,
        )