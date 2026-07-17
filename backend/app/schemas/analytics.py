from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, computed_field


# ----------------------------
# 1. Overview
# ----------------------------
class AnalyticsOverview(BaseModel):
    total_learning_hours: float
    total_xp: int
    level: int
    current_streak: int
    longest_streak: int
    tasks_completed: int
    tasks_total: int
    roadmaps_created: int
    mentor_sessions: int
    total_quizzes_taken: int = 0


# ----------------------------
# 2. Weekly Progress
# ----------------------------
class DailyProgressItem(BaseModel):
    date: date
    day: str  # "Mon", "Tue", etc.
    tasks_completed: int
    xp_earned: int
    hours: float


class WeeklyProgressResponse(BaseModel):
    days: list[DailyProgressItem]
    total_tasks: int
    total_xp: int
    total_hours: float


# ----------------------------
# 3. Topic Mastery
# ----------------------------
class TopicMasteryItem(BaseModel):
    week_number: int
    theme: str
    total_tasks: int
    completed_tasks: int
    completion_percentage: float


class TopicMasteryResponse(BaseModel):
    roadmap_title: str | None
    topics: list[TopicMasteryItem]


# ----------------------------
# 4. Time Spent
# ----------------------------
class TimeSpentByTypeItem(BaseModel):
    task_type: str
    tasks_completed: int
    estimated_hours: float
    hours: float = 0.0  # alias for frontend compatibility
    percentage: float = 0.0


class TimeSpentResponse(BaseModel):
    breakdown: list[TimeSpentByTypeItem]
    total_hours: float
    total_tasks: int


# ----------------------------
# 5. Consistency
# ----------------------------
class ActiveDayItem(BaseModel):
    date: date
    tasks_completed: int
    xp_earned: int


class ConsistencyResponse(BaseModel):
    consistency_score: float  # 0-100%
    active_days_last_30: int
    total_days_tracked: int
    current_streak: int
    longest_streak: int
    active_days: list[ActiveDayItem]


# ----------------------------
# 6. Activity Log
# ----------------------------
class ActivityLogItem(BaseModel):
    type: str  # "task_completed", "task_uncompleted", "chat_message"
    title: str
    detail: str | None = None
    xp: int = 0
    created_at: datetime


class ActivityLogResponse(BaseModel):
    activities: list[ActivityLogItem]
    total: int
