import uuid

from app.core.exceptions import AppException
from app.core.logging import logger
from app.repositories.gamification_repository import GamificationRepository
from app.schemas.gamification import (
    AchievementResponse,
    AchievementCheckResult,
    BadgeResponse,
    GamificationProfile,
    LeaderboardEntry,
    LeaderboardResponse,
)

# 16 predefined achievements
DEFAULT_ACHIEVEMENTS = [
    {"key": "streak_3", "name": "3-Day Streak", "description": "Maintain a 3-day learning streak", "category": "streak", "threshold": 3, "xp_reward": 15, "icon": "🔥"},
    {"key": "streak_7", "name": "Weekly Warrior", "description": "Maintain a 7-day learning streak", "category": "streak", "threshold": 7, "xp_reward": 30, "icon": "⚡"},
    {"key": "streak_14", "name": "Two-Week Champion", "description": "Maintain a 14-day learning streak", "category": "streak", "threshold": 14, "xp_reward": 50, "icon": "💪"},
    {"key": "streak_30", "name": "Monthly Master", "description": "Maintain a 30-day learning streak", "category": "streak", "threshold": 30, "xp_reward": 100, "icon": "👑"},
    {"key": "xp_100", "name": "First Hundred", "description": "Earn 100 XP", "category": "xp", "threshold": 100, "xp_reward": 10, "icon": "⭐"},
    {"key": "xp_500", "name": "XP Hunter", "description": "Earn 500 XP", "category": "xp", "threshold": 500, "xp_reward": 25, "icon": "🌟"},
    {"key": "xp_1000", "name": "Thousand Club", "description": "Earn 1,000 XP", "category": "xp", "threshold": 1000, "xp_reward": 50, "icon": "💎"},
    {"key": "xp_5000", "name": "XP Legend", "description": "Earn 5,000 XP", "category": "xp", "threshold": 5000, "xp_reward": 100, "icon": "🏆"},
    {"key": "tasks_1", "name": "First Step", "description": "Complete your first task", "category": "tasks", "threshold": 1, "xp_reward": 5, "icon": "🎯"},
    {"key": "tasks_10", "name": "Getting Started", "description": "Complete 10 tasks", "category": "tasks", "threshold": 10, "xp_reward": 20, "icon": "📝"},
    {"key": "tasks_50", "name": "Halfway Hero", "description": "Complete 50 tasks", "category": "tasks", "threshold": 50, "xp_reward": 50, "icon": "🚀"},
    {"key": "tasks_100", "name": "Century", "description": "Complete 100 tasks", "category": "tasks", "threshold": 100, "xp_reward": 100, "icon": "💯"},
    {"key": "quiz_first", "name": "Quiz Taker", "description": "Complete your first quiz", "category": "quiz", "threshold": 1, "xp_reward": 10, "icon": "📋"},
    {"key": "quiz_perfect", "name": "Perfect Score", "description": "Get 100% on any quiz", "category": "quiz", "threshold": 1, "xp_reward": 25, "icon": "🎯"},
    {"key": "quiz_10", "name": "Quiz Master", "description": "Complete 10 quizzes", "category": "quiz", "threshold": 10, "xp_reward": 40, "icon": "🧠"},
    {"key": "roadmap_first", "name": "Road Starter", "description": "Create your first roadmap", "category": "roadmap", "threshold": 1, "xp_reward": 10, "icon": "🗺️"},
]

DEFAULT_BADGES = [
    {"name": "Beginner", "description": "Started your learning journey"},
    {"name": "Consistent", "description": "7-day streak achieved"},
    {"name": "Scholar", "description": "Completed 50 tasks"},
    {"name": "Expert", "description": "Reached level 10"},
    {"name": "Champion", "description": "Completed a full roadmap"},
]


class GamificationService:
    def __init__(self, repo: GamificationRepository):
        self.repo = repo

    async def get_profile(
        self, user_id: uuid.UUID,
    ) -> GamificationProfile:
        """Get user's full gamification profile."""
        try:
            stats = await self.repo.get_user_stats(user_id)
            all_achievements = await self.repo.get_all_achievements()
            user_achievements = await self.repo.get_user_achievements(user_id)
            user_badges = await self.repo.get_user_badges(user_id)

            unlocked_ids = {
                str(ua.achievement_id) for ua in user_achievements
            }
            unlocked_map = {
                str(ua.achievement_id): ua.unlocked_at
                for ua in user_achievements
            }

            achievements = [
                AchievementResponse(
                    id=a.id,
                    key=a.key,
                    name=a.name,
                    description=a.description,
                    category=a.category,
                    threshold=a.threshold,
                    xp_reward=a.xp_reward,
                    icon=a.icon,
                    is_unlocked=str(a.id) in unlocked_ids,
                    unlocked_at=unlocked_map.get(str(a.id)),
                )
                for a in all_achievements
            ]

            badges = [
                BadgeResponse(
                    id=ub.badge.id,
                    name=ub.badge.name,
                    description=ub.badge.description,
                    icon_url=ub.badge.icon_url,
                    earned_at=ub.earned_at,
                )
                for ub in user_badges
            ]

            return GamificationProfile(
                total_xp=stats.xp if stats else 0,
                level=stats.level if stats else 1,
                current_streak=stats.current_streak if stats else 0,
                longest_streak=stats.longest_streak if stats else 0,
                total_learning_hours=stats.total_learning_hours if stats else 0.0,
                achievements_unlocked=len(unlocked_ids),
                achievements_total=len(all_achievements),
                badges_earned=len(user_badges),
                achievements=achievements,
                badges=badges,
            )
        except Exception as e:
            logger.exception(f"Gamification profile failed for {user_id}")
            raise AppException(
                f"Failed to get gamification profile: {e}", status_code=500,
            )

    async def get_achievements(
        self, user_id: uuid.UUID,
    ) -> list[AchievementResponse]:
        """Get all achievements with unlock status."""
        try:
            all_achievements = await self.repo.get_all_achievements()
            user_achievements = await self.repo.get_user_achievements(user_id)
            unlocked_ids = {str(ua.achievement_id) for ua in user_achievements}
            unlocked_map = {
                str(ua.achievement_id): ua.unlocked_at
                for ua in user_achievements
            }

            return [
                AchievementResponse(
                    id=a.id,
                    key=a.key,
                    name=a.name,
                    description=a.description,
                    category=a.category,
                    threshold=a.threshold,
                    xp_reward=a.xp_reward,
                    icon=a.icon,
                    is_unlocked=str(a.id) in unlocked_ids,
                    unlocked_at=unlocked_map.get(str(a.id)),
                )
                for a in all_achievements
            ]
        except Exception as e:
            logger.exception(f"Get achievements failed for {user_id}")
            raise AppException(
                f"Failed to get achievements: {e}", status_code=500,
            )

    async def get_leaderboard(
        self, user_id: uuid.UUID, limit: int = 20,
    ) -> LeaderboardResponse:
        """Get global leaderboard."""
        try:
            limit = max(1, min(limit, 100))
            entries_data = await self.repo.get_leaderboard(limit)
            entries = [LeaderboardEntry(**e) for e in entries_data]
            user_rank = await self.repo.get_user_rank(user_id)
            return LeaderboardResponse(entries=entries, user_rank=user_rank)
        except Exception as e:
            logger.exception(f"Leaderboard failed")
            raise AppException(
                f"Failed to get leaderboard: {e}", status_code=500,
            )

    async def check_achievements(
        self, user_id: uuid.UUID,
    ) -> AchievementCheckResult:
        """Check and award any newly earned achievements."""
        try:
            stats = await self.repo.get_user_stats(user_id)
            all_achievements = await self.repo.get_all_achievements()
            user_achievements = await self.repo.get_user_achievements(user_id)
            unlocked_ids = {str(ua.achievement_id) for ua in user_achievements}

            # Gather user metrics
            tasks_done = await self.repo.count_completed_tasks(user_id)
            quizzes_taken = await self.repo.count_quizzes_taken(user_id)
            has_perfect = await self.repo.has_perfect_quiz(user_id)
            roadmaps = await self.repo.count_roadmaps(user_id)
            has_complete_roadmap = await self.repo.has_completed_roadmap(user_id)

            user_xp = stats.xp if stats else 0
            streak = stats.longest_streak if stats else 0

            newly_unlocked = []
            total_xp = 0

            for a in all_achievements:
                if str(a.id) in unlocked_ids:
                    continue  # Already unlocked

                earned = False
                if a.category == "streak":
                    earned = streak >= a.threshold
                elif a.category == "xp":
                    earned = user_xp >= a.threshold
                elif a.category == "tasks":
                    earned = tasks_done >= a.threshold
                elif a.category == "quiz":
                    if a.key == "quiz_perfect":
                        earned = has_perfect
                    else:
                        earned = quizzes_taken >= a.threshold
                elif a.category == "roadmap":
                    if a.key == "roadmap_complete":
                        earned = has_complete_roadmap
                    else:
                        earned = roadmaps >= a.threshold

                if earned:
                    await self.repo.award_achievement(user_id, a.id)
                    await self.repo.add_xp(user_id, a.xp_reward)
                    total_xp += a.xp_reward

                    newly_unlocked.append(AchievementResponse(
                        id=a.id,
                        key=a.key,
                        name=a.name,
                        description=a.description,
                        category=a.category,
                        threshold=a.threshold,
                        xp_reward=a.xp_reward,
                        icon=a.icon,
                        is_unlocked=True,
                    ))

                    logger.info(
                        f"Achievement '{a.key}' unlocked for user {user_id} "
                        f"(+{a.xp_reward} XP)"
                    )

            await self.repo.commit()

            return AchievementCheckResult(
                newly_unlocked=newly_unlocked,
                total_xp_earned=total_xp,
            )

        except AppException:
            raise
        except Exception as e:
            logger.exception(f"Achievement check failed for {user_id}")
            raise AppException(
                f"Failed to check achievements: {e}", status_code=500,
            )

    async def seed_defaults(self) -> dict:
        """Seed default achievements and badges."""
        try:
            achievements_created = 0
            for a_data in DEFAULT_ACHIEVEMENTS:
                await self.repo.upsert_achievement(a_data)
                achievements_created += 1

            badges_created = 0
            for b_data in DEFAULT_BADGES:
                await self.repo.upsert_badge(**b_data)
                badges_created += 1

            await self.repo.commit()

            logger.info(
                f"Seeded {achievements_created} achievements, "
                f"{badges_created} badges"
            )

            return {
                "achievements_seeded": achievements_created,
                "badges_seeded": badges_created,
            }
        except Exception as e:
            logger.exception("Seed defaults failed")
            raise AppException(
                f"Failed to seed defaults: {e}", status_code=500,
            )
