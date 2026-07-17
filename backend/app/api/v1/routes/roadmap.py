import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.repositories.roadmap_repository import RoadmapRepository
from app.services.roadmap_service import RoadmapService
from app.schemas.roadmap import RoadmapGenerateRequest, RoadmapResponse
from app.utils.response import success_response
from app.core.exceptions import AppException
from app.api.v1.deps import get_current_user

router = APIRouter(prefix="/roadmap", tags=["AI Roadmap"])


def get_roadmap_service(db: Annotated[AsyncSession, Depends(get_db)]) -> RoadmapService:
    return RoadmapService(RoadmapRepository(db))


# ----------------------------
# Get Lesson for Task (lazy generation)
# ----------------------------
@router.get("/task/{task_id}/lesson")
async def get_task_lesson(
    task_id: uuid.UUID,
    current_user=Depends(get_current_user),
    service: Annotated[RoadmapService, Depends(get_roadmap_service)] = None,
):
    lesson = await service.get_or_generate_lesson(current_user.id, task_id)
    return success_response(data=lesson, message="Lesson loaded")


class RoadmapUpdateRequest(BaseModel):
    title: str | None = None
    is_archived: bool | None = None
    is_favorite: bool | None = None
    is_active: bool | None = None


# ----------------------------
# Generate
# ----------------------------
@router.post("/generate")
async def generate_roadmap(
    data: RoadmapGenerateRequest,
    current_user=Depends(get_current_user),
    service: Annotated[RoadmapService, Depends(get_roadmap_service)] = None,
):
    roadmap = await service.generate_and_store(current_user.id, data)
    return success_response(data=RoadmapResponse.model_validate(roadmap), message="Roadmap generated successfully")


# ----------------------------
# List All
# ----------------------------
@router.get("/list")
async def list_roadmaps(
    current_user=Depends(get_current_user),
    service: Annotated[RoadmapService, Depends(get_roadmap_service)] = None,
    status: str | None = Query(default=None, description="Filter: active, archived, favorite"),
    sort: str = Query(default="newest", description="Sort: newest, oldest, alphabetical"),
    limit: int = Query(default=20, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
):
    result = await service.list_roadmaps(
        current_user.id, status, sort, limit, offset,
    )
    return success_response(data=result, message="Roadmaps fetched")


# ----------------------------
# Active
# ----------------------------
@router.get("/active")
async def get_active_roadmap(
    current_user=Depends(get_current_user),
    service: Annotated[RoadmapService, Depends(get_roadmap_service)] = None,
):
    roadmap = await service.get_active(current_user.id)
    if not roadmap:
        raise AppException("No active roadmap found", status_code=404)
    return success_response(data=RoadmapResponse.model_validate(roadmap))


# ----------------------------
# Get by ID
# ----------------------------
@router.get("/{roadmap_id}")
async def get_roadmap(
    roadmap_id: str,
    current_user=Depends(get_current_user),
    service: Annotated[RoadmapService, Depends(get_roadmap_service)] = None,
):
    roadmap = await service.get_by_id(roadmap_id)
    if not roadmap or str(roadmap.user_id) != str(current_user.id):
        raise AppException("Roadmap not found", status_code=404)
    return success_response(data=RoadmapResponse.model_validate(roadmap))


# ----------------------------
# Update (rename, archive, favorite, activate)
# ----------------------------
@router.patch("/{roadmap_id}")
async def update_roadmap(
    roadmap_id: uuid.UUID,
    data: RoadmapUpdateRequest,
    current_user=Depends(get_current_user),
    service: Annotated[RoadmapService, Depends(get_roadmap_service)] = None,
):
    updates = data.model_dump(exclude_none=True)
    roadmap = await service.update_roadmap(current_user.id, roadmap_id, updates)
    return success_response(
        data=RoadmapResponse.model_validate(roadmap),
        message="Roadmap updated",
    )


# ----------------------------
# Delete (soft)
# ----------------------------
@router.delete("/{roadmap_id}")
async def delete_roadmap(
    roadmap_id: uuid.UUID,
    current_user=Depends(get_current_user),
    service: Annotated[RoadmapService, Depends(get_roadmap_service)] = None,
):
    await service.delete_roadmap(current_user.id, roadmap_id)
    return success_response(message="Roadmap deleted")


# ----------------------------
# Duplicate
# ----------------------------
@router.post("/{roadmap_id}/duplicate")
async def duplicate_roadmap(
    roadmap_id: uuid.UUID,
    current_user=Depends(get_current_user),
    service: Annotated[RoadmapService, Depends(get_roadmap_service)] = None,
):
    roadmap = await service.duplicate_roadmap(current_user.id, roadmap_id)
    return success_response(
        data=RoadmapResponse.model_validate(roadmap),
        message="Roadmap duplicated",
    )