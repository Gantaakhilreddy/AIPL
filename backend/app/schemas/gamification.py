import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AchievementResponse(BaseModel):
    id: uuid.UUID
    key: str
    name: str
    description: str
    category: str
    threshold: int
    xp_reward: int
    icon: str
    is_unlocked: bool = False
    unlocked_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class BadgeResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    icon_url: str | None
    earned_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class GamificationProfile(BaseModel):
    total_xp: int
    level: int
    current_streak: int
    longest_streak: int
    total_learning_hours: float
    achievements_unlocked: int
    achievements_total: int
    badges_earned: int
    achievements: list[AchievementResponse] = []
    badges: list[BadgeResponse] = []


class LeaderboardEntry(BaseModel):
    rank: int
    user_id: uuid.UUID
    full_name: str | None
    xp: int
    level: int
    current_streak: int

    model_config = ConfigDict(from_attributes=True)


class LeaderboardResponse(BaseModel):
    entries: list[LeaderboardEntry]
    user_rank: int | None = None


class AchievementCheckResult(BaseModel):
    newly_unlocked: list[AchievementResponse]
    total_xp_earned: int
