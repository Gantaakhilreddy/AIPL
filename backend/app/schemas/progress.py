import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class TaskToggleRequest(BaseModel):
    task_id: uuid.UUID


class TaskToggleResponse(BaseModel):
    task_id: uuid.UUID
    is_completed: bool
    xp_earned: int
    current_streak: int
    total_xp: int

    model_config = ConfigDict(from_attributes=True)


class ProgressHistoryItem(BaseModel):
    task_title: str
    action: str
    xp_earned: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RoadmapProgressResponse(BaseModel):
    roadmap_id: uuid.UUID
    title: str
    total_tasks: int
    completed_tasks: int
    completion_percentage: float
    total_xp_earned: int

    model_config = ConfigDict(from_attributes=True)
