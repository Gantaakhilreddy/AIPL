import uuid
from datetime import datetime, date

from pydantic import BaseModel, ConfigDict


# ----------------------------
# Calendar Event Model
# ----------------------------
class CalendarEvent(BaseModel):
    id: uuid.UUID | None = None
    title: str
    description: str | None = None
    event_type: str  # "task", "quiz", "revision", "milestone"
    date: date
    time: str | None = None  # "09:00"
    is_completed: bool = False
    roadmap_id: uuid.UUID | None = None
    task_id: uuid.UUID | None = None


# ----------------------------
# Daily Schedule
# ----------------------------
class DailyScheduleResponse(BaseModel):
    date: date
    events: list[CalendarEvent]
    total_events: int
    completed_events: int


# ----------------------------
# Weekly Schedule
# ----------------------------
class WeeklyScheduleResponse(BaseModel):
    start_date: date
    end_date: date
    days: list[DailyScheduleResponse]


# ----------------------------
# Milestones
# ----------------------------
class MilestoneItem(BaseModel):
    week_number: int
    theme: str
    target_date: date
    is_completed: bool
    tasks_total: int
    tasks_completed: int
    completion_percentage: float


class MilestonesResponse(BaseModel):
    roadmap_title: str | None
    milestones: list[MilestoneItem]


# ----------------------------
# Reminders
# ----------------------------
class ReminderItem(BaseModel):
    type: str  # "quiz", "revision", "task"
    title: str
    description: str | None = None
    due_date: date
    priority: str = "normal"  # "high", "normal", "low"


class RemindersResponse(BaseModel):
    reminders: list[ReminderItem]
    total: int
