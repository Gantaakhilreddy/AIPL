import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


# ----------------------------
# Requests
# ----------------------------
class QuizGenerateRequest(BaseModel):
    topic: str = Field(..., min_length=1, max_length=255)
    quiz_type: Literal["mcq", "coding", "flashcard", "mixed"] = "mcq"
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    num_questions: int = Field(default=5, ge=1, le=50)
    roadmap_id: uuid.UUID | None = None


class TaskQuizRequest(BaseModel):
    """Request to generate a quiz for a specific roadmap task/day."""
    num_questions: int = Field(default=5, ge=1, le=20)
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    quiz_type: Literal["mcq", "coding", "flashcard", "mixed"] = "mcq"
    regenerate: bool = False


class AnswerItem(BaseModel):
    question_id: uuid.UUID
    answer: str


class QuizSubmitRequest(BaseModel):
    answers: list[AnswerItem]


# ----------------------------
# Responses
# ----------------------------
class QuestionResponse(BaseModel):
    id: uuid.UUID
    question_type: str
    question: str
    options: list | None = None
    order: int

    model_config = ConfigDict(from_attributes=True)


class QuestionDetailResponse(QuestionResponse):
    """Includes correct answer and explanation (for review)."""
    correct_answer: str
    explanation: str | None = None

    model_config = ConfigDict(from_attributes=True)


class QuizResponse(BaseModel):
    id: uuid.UUID
    title: str
    topic: str
    quiz_type: str
    difficulty: str
    total_questions: int
    created_at: datetime
    questions: list[QuestionResponse] = []

    model_config = ConfigDict(from_attributes=True)


class AnswerResultItem(BaseModel):
    question_id: uuid.UUID
    user_answer: str
    correct_answer: str
    is_correct: bool
    explanation: str | None = None


class QuizSubmitResponse(BaseModel):
    quiz_id: uuid.UUID
    score: int
    total: int
    percentage: float
    xp_earned: int
    results: list[AnswerResultItem]


class QuizHistoryItem(BaseModel):
    quiz_id: uuid.UUID
    title: str
    topic: str
    quiz_type: str
    difficulty: str
    score: int
    total: int
    percentage: float
    xp_earned: int
    completed_at: datetime

    model_config = ConfigDict(from_attributes=True)


class QuizReviewResponse(BaseModel):
    quiz_id: uuid.UUID
    title: str
    topic: str
    score: int
    total: int
    percentage: float
    questions: list[QuestionDetailResponse]
    user_answers: list[AnswerResultItem]
