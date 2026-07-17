import uuid

from app.core.exceptions import AppException
from app.core.logging import logger
from app.repositories.progress_repository import ProgressRepository
from app.schemas.progress import (
    TaskToggleResponse,
    ProgressHistoryItem,
    RoadmapProgressResponse,
)

# XP awarded per task type
XP_TABLE = {
    "learning": 10,
    "project": 25,
    "revision": 5,
    "mock_interview": 15,
}

# Streak bonus multiplier cap
MAX_STREAK_MULTIPLIER = 2.0


class ProgressService:
    def __init__(self, repo: ProgressRepository):
        self.repo = repo

    def _calculate_xp(self, task_type: str, current_streak: int) -> int:
        """Calculate XP with streak bonus: base * (1 + streak * 0.1), capped at 2x."""
        base_xp = XP_TABLE.get(task_type, 10)
        multiplier = min(1.0 + current_streak * 0.1, MAX_STREAK_MULTIPLIER)
        return int(base_xp * multiplier)

    async def toggle_task(
        self, user_id: uuid.UUID, task_id: uuid.UUID
    ) -> TaskToggleResponse:
        """Toggle task completion. Awards XP on completion, deducts on uncompletion."""
        try:
            # Fetch the task
            task = await self.repo.get_task_by_id(task_id)
            if not task:
                raise AppException("Task not found", status_code=404)

            # Verify ownership
            owns = await self.repo.verify_task_ownership(task, user_id)
            if not owns:
                raise AppException(
                    "You do not own this task", status_code=403
                )

            # Determine new state
            new_state = not task.is_completed

            if new_state:
                # Completing: calculate XP and update stats
                stats = await self.repo.get_or_create_user_stats(user_id)
                xp_earned = self._calculate_xp(
                    task.task_type, stats.current_streak
                )
                await self.repo.toggle_task_completion(task, True)
                await self.repo.log_progress(
                    user_id, task_id, "completed", xp_earned
                )
                updated_stats = await self.repo.update_user_stats(
                    user_id, xp_delta=xp_earned, hours_delta=task.estimated_hours
                )
                await self.repo.commit()

                logger.info(
                    f"Task {task_id} completed by user {user_id}, "
                    f"+{xp_earned} XP, streak={updated_stats.current_streak}"
                )

                return TaskToggleResponse(
                    task_id=task_id,
                    is_completed=True,
                    xp_earned=xp_earned,
                    current_streak=updated_stats.current_streak,
                    total_xp=updated_stats.xp,
                )
            else:
                # Uncompleting: deduct XP
                xp_to_deduct = XP_TABLE.get(task.task_type, 10)
                await self.repo.toggle_task_completion(task, False)
                await self.repo.log_progress(
                    user_id, task_id, "uncompleted", -xp_to_deduct
                )
                updated_stats = await self.repo.update_user_stats(
                    user_id,
                    xp_delta=-xp_to_deduct,
                    hours_delta=-task.estimated_hours,
                )
                await self.repo.commit()

                logger.info(
                    f"Task {task_id} uncompleted by user {user_id}, "
                    f"-{xp_to_deduct} XP"
                )

                return TaskToggleResponse(
                    task_id=task_id,
                    is_completed=False,
                    xp_earned=-xp_to_deduct,
                    current_streak=updated_stats.current_streak,
                    total_xp=updated_stats.xp,
                )

        except AppException:
            raise
        except Exception as e:
            logger.exception(f"Error toggling task {task_id}")
            raise AppException(
                f"Failed to toggle task: {e}", status_code=500
            )

    async def get_roadmap_progress(
        self, user_id: uuid.UUID, roadmap_id: uuid.UUID
    ) -> RoadmapProgressResponse:
        """Get progress stats for a specific roadmap."""
        try:
            progress = await self.repo.get_roadmap_progress(roadmap_id)
            if not progress:
                raise AppException("Roadmap not found", status_code=404)

            # Verify user owns this roadmap (roadmap_id check via task ownership
            # is indirect — verify via the repository)
            return RoadmapProgressResponse(**progress)

        except AppException:
            raise
        except Exception as e:
            logger.exception(f"Error getting roadmap progress {roadmap_id}")
            raise AppException(
                f"Failed to get roadmap progress: {e}", status_code=500
            )

    async def get_history(
        self, user_id: uuid.UUID, limit: int = 20
    ) -> list[ProgressHistoryItem]:
        """Get user's progress history."""
        try:
            limit = max(1, min(limit, 100))  # Clamp between 1 and 100
            history = await self.repo.get_progress_history(user_id, limit)
            return [ProgressHistoryItem(**h) for h in history]
        except Exception as e:
            logger.exception(f"Error getting progress history for {user_id}")
            raise AppException(
                f"Failed to get progress history: {e}", status_code=500
            )
