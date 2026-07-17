import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.repositories.quiz_repository import QuizRepository
from app.services.quiz_service import QuizService
from app.schemas.quiz import QuizGenerateRequest, QuizSubmitRequest, TaskQuizRequest
from app.utils.response import success_response
from app.api.v1.deps import get_current_user

router = APIRouter(prefix="/quiz", tags=["Quiz Engine"])


def get_quiz_service(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> QuizService:
    return QuizService(QuizRepository(db))


# ----------------------------
# Generate Quiz
# ----------------------------
@router.post("/generate")
async def generate_quiz(
    data: QuizGenerateRequest,
    current_user=Depends(get_current_user),
    service: Annotated[QuizService, Depends(get_quiz_service)] = None,
):
    quiz = await service.generate_quiz(current_user.id, data)
    return success_response(
        data=quiz,
        message="Quiz generated successfully",
    )


# ----------------------------
# Generate Quiz for Roadmap Task
# ----------------------------
@router.post("/generate-for-task/{task_id}")
async def generate_quiz_for_task(
    task_id: uuid.UUID,
    data: TaskQuizRequest,
    current_user=Depends(get_current_user),
    service: Annotated[QuizService, Depends(get_quiz_service)] = None,
):
    quiz = await service.generate_quiz_for_task(
        user_id=current_user.id,
        task_id=task_id,
        num_questions=data.num_questions,
        difficulty=data.difficulty,
        quiz_type=data.quiz_type,
        regenerate=data.regenerate,
    )
    return success_response(
        data=quiz,
        message="Task quiz generated successfully",
    )


# ----------------------------
# Get Quiz (without answers)
# ----------------------------
@router.get("/{quiz_id}")
async def get_quiz(
    quiz_id: uuid.UUID,
    current_user=Depends(get_current_user),
    service: Annotated[QuizService, Depends(get_quiz_service)] = None,
):
    quiz = await service.get_quiz(current_user.id, quiz_id)
    return success_response(
        data=quiz,
        message="Quiz fetched successfully",
    )


# ----------------------------
# Submit Quiz Answers
# ----------------------------
@router.post("/{quiz_id}/submit")
async def submit_quiz(
    quiz_id: uuid.UUID,
    data: QuizSubmitRequest,
    current_user=Depends(get_current_user),
    service: Annotated[QuizService, Depends(get_quiz_service)] = None,
):
    result = await service.submit_quiz(current_user.id, quiz_id, data)
    return success_response(
        data=result,
        message="Quiz submitted successfully",
    )


# ----------------------------
# Quiz History
# ----------------------------
@router.get("/history/list")
async def get_quiz_history(
    current_user=Depends(get_current_user),
    service: Annotated[QuizService, Depends(get_quiz_service)] = None,
    limit: int = Query(default=20, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
):
    history = await service.get_history(current_user.id, limit, offset)
    return success_response(
        data=history,
        message="Quiz history fetched successfully",
    )


# ----------------------------
# Review Quiz (with answers)
# ----------------------------
@router.get("/{quiz_id}/review")
async def review_quiz(
    quiz_id: uuid.UUID,
    current_user=Depends(get_current_user),
    service: Annotated[QuizService, Depends(get_quiz_service)] = None,
):
    review = await service.review_quiz(current_user.id, quiz_id)
    return success_response(
        data=review,
        message="Quiz review fetched successfully",
    )
