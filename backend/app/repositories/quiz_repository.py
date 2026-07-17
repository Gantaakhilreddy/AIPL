import uuid

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.quiz import Quiz, QuizQuestion, QuizAttempt


class QuizRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_quiz(
        self,
        user_id: uuid.UUID,
        title: str,
        topic: str,
        quiz_type: str,
        difficulty: str,
        questions: list[dict],
        roadmap_id: uuid.UUID | None = None,
    ) -> Quiz:
        """Create a quiz with its questions."""
        quiz = Quiz(
            user_id=user_id,
            roadmap_id=roadmap_id,
            title=title,
            topic=topic,
            quiz_type=quiz_type,
            difficulty=difficulty,
            total_questions=len(questions),
        )
        self.db.add(quiz)
        await self.db.flush()

        for i, q in enumerate(questions):
            question = QuizQuestion(
                quiz_id=quiz.id,
                question_type=q.get("question_type", "mcq"),
                question=q["question"],
                options=q.get("options"),
                correct_answer=q["correct_answer"],
                explanation=q.get("explanation"),
                order=i + 1,
            )
            self.db.add(question)

        await self.db.commit()
        return await self.get_quiz_by_id(quiz.id)

    async def get_quiz_by_id(self, quiz_id: uuid.UUID) -> Quiz | None:
        """Get quiz with questions eagerly loaded."""
        stmt = (
            select(Quiz)
            .options(selectinload(Quiz.questions))
            .where(Quiz.id == quiz_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def create_attempt(
        self,
        quiz_id: uuid.UUID,
        user_id: uuid.UUID,
        score: int,
        total: int,
        percentage: float,
        answers: list[dict],
        xp_earned: int,
    ) -> QuizAttempt:
        """Record a quiz attempt."""
        attempt = QuizAttempt(
            quiz_id=quiz_id,
            user_id=user_id,
            score=score,
            total=total,
            percentage=percentage,
            answers=answers,
            xp_earned=xp_earned,
        )
        self.db.add(attempt)
        await self.db.commit()
        await self.db.refresh(attempt)
        return attempt

    async def get_attempt(
        self, quiz_id: uuid.UUID, user_id: uuid.UUID,
    ) -> QuizAttempt | None:
        """Get the latest attempt for a quiz by a user."""
        stmt = (
            select(QuizAttempt)
            .where(
                QuizAttempt.quiz_id == quiz_id,
                QuizAttempt.user_id == user_id,
            )
            .order_by(QuizAttempt.completed_at.desc())
        )
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def get_history(
        self, user_id: uuid.UUID, limit: int = 20, offset: int = 0,
    ) -> list[dict]:
        """Get user's quiz attempt history."""
        stmt = (
            select(QuizAttempt, Quiz.title, Quiz.topic, Quiz.quiz_type, Quiz.difficulty)
            .join(Quiz, QuizAttempt.quiz_id == Quiz.id)
            .where(QuizAttempt.user_id == user_id)
            .order_by(QuizAttempt.completed_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.db.execute(stmt)
        rows = result.all()

        return [
            {
                "quiz_id": attempt.quiz_id,
                "title": title,
                "topic": topic,
                "quiz_type": quiz_type,
                "difficulty": difficulty,
                "score": attempt.score,
                "total": attempt.total,
                "percentage": attempt.percentage,
                "xp_earned": attempt.xp_earned,
                "completed_at": attempt.completed_at,
            }
            for attempt, title, topic, quiz_type, difficulty in rows
        ]

    async def commit(self) -> None:
        await self.db.commit()
