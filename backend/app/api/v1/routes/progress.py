import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.repositories.progress_repository import ProgressRepository
from app.services.progress_service import ProgressService
from app.schemas.progress import TaskToggleRequest
from app.utils.response import success_response
from app.api.v1.deps import get_current_user

router = APIRouter(prefix="/progress", tags=["Progress Tracking"])


def get_progress_service(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ProgressService:
    return ProgressService(ProgressRepository(db))


# ----------------------------
# Toggle Task Completion
# ----------------------------
@router.post("/toggle")
async def toggle_task(
    data: TaskToggleRequest,
    current_user=Depends(get_current_user),
    service: Annotated[ProgressService, Depends(get_progress_service)] = None,
):
    result = await service.toggle_task(current_user.id, data.task_id)
    action = "completed" if result.is_completed else "uncompleted"
    return success_response(
        data=result,
        message=f"Task {action} successfully",
    )


# ----------------------------
# Get Roadmap Progress
# ----------------------------
@router.get("/roadmap/{roadmap_id}")
async def get_roadmap_progress(
    roadmap_id: uuid.UUID,
    current_user=Depends(get_current_user),
    service: Annotated[ProgressService, Depends(get_progress_service)] = None,
):
    progress = await service.get_roadmap_progress(
        current_user.id, roadmap_id
    )
    return success_response(
        data=progress,
        message="Roadmap progress fetched successfully",
    )


# ----------------------------
# Get Progress History
# ----------------------------
@router.get("/history")
async def get_progress_history(
    current_user=Depends(get_current_user),
    service: Annotated[ProgressService, Depends(get_progress_service)] = None,
    limit: int = Query(default=20, ge=1, le=100),
):
    history = await service.get_history(current_user.id, limit)
    return success_response(
        data=history,
        message="Progress history fetched successfully",
    )
