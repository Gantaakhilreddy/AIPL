import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.repositories.mentor_repository import MentorRepository
from app.services.mentor_service import MentorService
from app.schemas.mentor import CreateSessionRequest, SendMessageRequest
from app.utils.response import success_response
from app.api.v1.deps import get_current_user

router = APIRouter(prefix="/mentor", tags=["AI Mentor"])


def get_mentor_service(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MentorService:
    return MentorService(MentorRepository(db))


# ----------------------------
# Create Chat Session
# ----------------------------
@router.post("/sessions")
async def create_session(
    data: CreateSessionRequest,
    current_user=Depends(get_current_user),
    service: Annotated[MentorService, Depends(get_mentor_service)] = None,
):
    session = await service.create_session(
        current_user.id, data.resolved_title,
    )
    return success_response(
        data=session,
        message="Chat session created successfully",
    )


# ----------------------------
# Send Message (Chat)
# ----------------------------
@router.post("/chat")
async def send_message(
    data: SendMessageRequest,
    current_user=Depends(get_current_user),
    service: Annotated[MentorService, Depends(get_mentor_service)] = None,
):
    reply = await service.send_message(
        current_user.id, data.session_id, data.message,
    )
    return success_response(
        data=reply,
        message="Mentor response received",
    )


# ----------------------------
# List Chat Sessions
# ----------------------------
@router.get("/sessions")
async def list_sessions(
    current_user=Depends(get_current_user),
    service: Annotated[MentorService, Depends(get_mentor_service)] = None,
    limit: int = Query(default=20, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
):
    sessions = await service.list_sessions(
        current_user.id, limit, offset,
    )
    return success_response(
        data=sessions,
        message="Chat sessions fetched successfully",
    )


# ----------------------------
# Get Session Detail
# ----------------------------
@router.get("/sessions/{session_id}")
async def get_session(
    session_id: uuid.UUID,
    current_user=Depends(get_current_user),
    service: Annotated[MentorService, Depends(get_mentor_service)] = None,
):
    session = await service.get_session(current_user.id, session_id)
    return success_response(
        data=session,
        message="Chat session fetched successfully",
    )


# ----------------------------
# Delete Session
# ----------------------------
@router.delete("/sessions/{session_id}")
async def delete_session(
    session_id: uuid.UUID,
    current_user=Depends(get_current_user),
    service: Annotated[MentorService, Depends(get_mentor_service)] = None,
):
    await service.delete_session(current_user.id, session_id)
    return success_response(
        message="Chat session deleted successfully",
    )
