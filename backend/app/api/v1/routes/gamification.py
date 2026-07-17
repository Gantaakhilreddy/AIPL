from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.repositories.gamification_repository import GamificationRepository
from app.services.gamification_service import GamificationService
from app.utils.response import success_response
from app.api.v1.deps import get_current_user

router = APIRouter(prefix="/gamification", tags=["Gamification"])


def get_gamification_service(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> GamificationService:
    return GamificationService(GamificationRepository(db))


@router.get("/profile")
async def get_profile(
    current_user=Depends(get_current_user),
    service: Annotated[GamificationService, Depends(get_gamification_service)] = None,
):
    profile = await service.get_profile(current_user.id)
    return success_response(data=profile, message="Gamification profile fetched")


@router.get("/achievements")
async def get_achievements(
    current_user=Depends(get_current_user),
    service: Annotated[GamificationService, Depends(get_gamification_service)] = None,
):
    achievements = await service.get_achievements(current_user.id)
    return success_response(data=achievements, message="Achievements fetched")


@router.get("/leaderboard")
async def get_leaderboard(
    current_user=Depends(get_current_user),
    service: Annotated[GamificationService, Depends(get_gamification_service)] = None,
    limit: int = Query(default=20, ge=1, le=100),
):
    board = await service.get_leaderboard(current_user.id, limit)
    return success_response(data=board, message="Leaderboard fetched")


@router.post("/check")
async def check_achievements(
    current_user=Depends(get_current_user),
    service: Annotated[GamificationService, Depends(get_gamification_service)] = None,
):
    result = await service.check_achievements(current_user.id)
    return success_response(data=result, message="Achievement check completed")


@router.post("/seed")
async def seed_defaults(
    service: Annotated[GamificationService, Depends(get_gamification_service)] = None,
):
    result = await service.seed_defaults()
    return success_response(data=result, message="Defaults seeded successfully")
