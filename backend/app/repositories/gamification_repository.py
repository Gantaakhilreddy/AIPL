import uuid

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.dashboard import UserStats, Badge, UserBadge
from app.models.gamification import Achievement, UserAchievement
from app.models.user import User


class GamificationRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    # ------------------------------------------------------------------
    # Achievements
    # ------------------------------------------------------------------
    async def get_all_achievements(self) -> list[Achievement]:
        stmt = select(Achievement).order_by(Achievement.category, Achievement.threshold)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_user_achievements(
        self, user_id: uuid.UUID,
    ) -> list[UserAchievement]:
        stmt = (
            select(UserAchievement)
            .options(selectinload(UserAchievement.achievement))
            .where(UserAchievement.user_id == user_id)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def has_achievement(
        self, user_id: uuid.UUID, achievement_id: uuid.UUID,
    ) -> bool:
        stmt = select(UserAchievement).where(
            UserAchievement.user_id == user_id,
            UserAchievement.achievement_id == achievement_id,
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def award_achievement(
        self, user_id: uuid.UUID, achievement_id: uuid.UUID,
    ) -> UserAchievement:
        ua = UserAchievement(
            user_id=user_id,
            achievement_id=achievement_id,
        )
        self.db.add(ua)
        await self.db.flush()
        return ua

    # ------------------------------------------------------------------
    # User Stats
    # ------------------------------------------------------------------
    async def get_user_stats(self, user_id: uuid.UUID) -> UserStats | None:
        stmt = select(UserStats).where(UserStats.user_id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def add_xp(self, user_id: uuid.UUID, xp: int) -> None:
        stats = await self.get_user_stats(user_id)
        if stats:
            stats.xp += xp
            stats.level = max(1, stats.xp // 100 + 1)
            await self.db.flush()

    # ------------------------------------------------------------------
    # Badges
    # ------------------------------------------------------------------
    async def get_user_badges(self, user_id: uuid.UUID) -> list[UserBadge]:
        stmt = (
            select(UserBadge)
            .options(selectinload(UserBadge.badge))
            .where(UserBadge.user_id == user_id)
            .order_by(UserBadge.earned_at.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    # ------------------------------------------------------------------
    # Leaderboard
    # ------------------------------------------------------------------
    async def get_leaderboard(self, limit: int = 20) -> list[dict]:
        stmt = (
            select(
                UserStats.user_id,
                UserStats.xp,
                UserStats.level,
                UserStats.current_streak,
                User.full_name,
            )
            .join(User, UserStats.user_id == User.id)
            .order_by(UserStats.xp.desc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        rows = result.all()

        entries = []
        for rank, (user_id, xp, level, streak, name) in enumerate(rows, 1):
            entries.append({
                "rank": rank,
                "user_id": user_id,
                "full_name": name,
                "xp": xp,
                "level": level,
                "current_streak": streak,
            })
        return entries

    async def get_user_rank(self, user_id: uuid.UUID) -> int | None:
        stats = await self.get_user_stats(user_id)
        if not stats:
            return None
        stmt = (
            select(func.count(UserStats.id))
            .where(UserStats.xp > stats.xp)
        )
        result = await self.db.execute(stmt)
        ahead = result.scalar() or 0
        return ahead + 1

    # ------------------------------------------------------------------
    # Counters for achievement checks
    # ------------------------------------------------------------------
    async def count_completed_tasks(self, user_id: uuid.UUID) -> int:
        from app.models.progress import ProgressLog
        stmt = (
            select(func.count(ProgressLog.id))
            .where(
                ProgressLog.user_id == user_id,
                ProgressLog.action == "completed",
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar() or 0

    async def count_quizzes_taken(self, user_id: uuid.UUID) -> int:
        from app.models.quiz import QuizAttempt
        stmt = (
            select(func.count(QuizAttempt.id))
            .where(QuizAttempt.user_id == user_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar() or 0

    async def has_perfect_quiz(self, user_id: uuid.UUID) -> bool:
        from app.models.quiz import QuizAttempt
        stmt = (
            select(QuizAttempt)
            .where(
                QuizAttempt.user_id == user_id,
                QuizAttempt.percentage >= 100.0,
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def count_roadmaps(self, user_id: uuid.UUID) -> int:
        from app.models.roadmap import Roadmap
        stmt = (
            select(func.count(Roadmap.id))
            .where(Roadmap.user_id == user_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar() or 0

    async def has_completed_roadmap(self, user_id: uuid.UUID) -> bool:
        from app.models.roadmap import Roadmap, RoadmapWeek, RoadmapTask
        stmt = (
            select(Roadmap)
            .options(
                selectinload(Roadmap.weeks).selectinload(RoadmapWeek.tasks)
            )
            .where(Roadmap.user_id == user_id)
        )
        result = await self.db.execute(stmt)
        roadmaps = result.scalars().all()
        for roadmap in roadmaps:
            tasks = [t for w in roadmap.weeks for t in w.tasks]
            if tasks and all(t.is_completed for t in tasks):
                return True
        return False

    async def count_mentor_sessions(self, user_id: uuid.UUID) -> int:
        from app.models.mentor import ChatSession
        stmt = (
            select(func.count(ChatSession.id))
            .where(ChatSession.user_id == user_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar() or 0

    # ------------------------------------------------------------------
    # Seeding
    # ------------------------------------------------------------------
    async def upsert_achievement(self, data: dict) -> Achievement:
        stmt = select(Achievement).where(Achievement.key == data["key"])
        result = await self.db.execute(stmt)
        existing = result.scalar_one_or_none()
        if existing:
            return existing
        achievement = Achievement(**data)
        self.db.add(achievement)
        await self.db.flush()
        return achievement

    async def upsert_badge(self, name: str, description: str, icon_url: str | None = None) -> Badge:
        stmt = select(Badge).where(Badge.name == name)
        result = await self.db.execute(stmt)
        existing = result.scalar_one_or_none()
        if existing:
            return existing
        badge = Badge(name=name, description=description, icon_url=icon_url)
        self.db.add(badge)
        await self.db.flush()
        return badge

    async def commit(self) -> None:
        await self.db.commit()
