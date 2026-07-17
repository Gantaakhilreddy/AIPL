from typing import Annotated
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.repositories.dashboard_repository import DashboardRepository
from app.services.dashboard_service import DashboardService
from app.utils.response import success_response
from app.api.v1.deps import get_current_user

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


def get_dashboard_service(db: Annotated[AsyncSession, Depends(get_db)]) -> DashboardService:
    return DashboardService(DashboardRepository(db))


@router.get("/summary")
async def get_dashboard_summary(
    current_user=Depends(get_current_user),
    service: Annotated[DashboardService, Depends(get_dashboard_service)] = None,
):
    summary = await service.get_summary(current_user.id)
    return success_response(data=summary, message="Dashboard summary fetched successfully")