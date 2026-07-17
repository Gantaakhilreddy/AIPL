from datetime import date, datetime
from pydantic import BaseModel


class TodayTaskItem(BaseModel):
    id: str
    title: str
    is_completed: bool


class BadgeItem(BaseModel):
    name: str
    description: str | None
    icon_url: str | None
    earned_at: str


class WeeklyProgressItem(BaseModel):
    day: str
    hours: float
    tasks_completed: int


class RecentActivityItem(BaseModel):
    type: str
    title: str
    detail: str | None = None
    xp: int = 0
    created_at: str


class RecentQuizItem(BaseModel):
    title: str
    score: int
    total: int
    percentage: float
    completed_at: str


class DashboardSummary(BaseModel):
    # Core stats
    total_learning_hours: float
    xp: int
    level: int
    current_streak: int
    longest_streak: int
    completion_percentage: float
    current_roadmap_title: str | None
    # Roadmap counts
    total_roadmaps: int = 0
    active_roadmaps: int = 0
    completed_roadmaps: int = 0
    # Task stats
    total_tasks: int = 0
    tasks_completed: int = 0
    # Quiz stats
    total_quizzes: int = 0
    quiz_accuracy: float = 0.0
    average_quiz_score: float = 0.0
    # Mentor stats
    mentor_sessions: int = 0
    # Lists
    today_tasks: list[TodayTaskItem] = []
    badges: list[BadgeItem] = []
    weekly_progress: list[WeeklyProgressItem] = []
    recent_activities: list[RecentActivityItem] = []
    recent_quizzes: list[RecentQuizItem] = []