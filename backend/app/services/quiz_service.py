import json
import uuid

from groq import Groq

from app.core.config import settings
from app.core.exceptions import AppException
from app.core.logging import logger
from app.repositories.quiz_repository import QuizRepository
from app.schemas.quiz import (
    QuizGenerateRequest,
    QuizResponse,
    QuestionResponse,
    QuizSubmitRequest,
    QuizSubmitResponse,
    AnswerResultItem,
    QuizHistoryItem,
    QuizReviewResponse,
    QuestionDetailResponse,
)

client = Groq(api_key=settings.GROQ_API_KEY)

MAX_RETRIES = 2
XP_PER_QUIZ_MAX = 20

QUIZ_SYSTEM_PROMPT = """\
You are a quiz generator for programming education.

Return ONLY valid JSON. No markdown. No explanation. No wrapping in ```.

Generate questions based on the given topic, type, and difficulty.

For MCQ questions, return:
{
  "questions": [
    {
      "question_type": "mcq",
      "question": "...",
      "options": ["A) ...", "B) ...", "C) ...", "D) ..."],
      "correct_answer": "A",
      "explanation": "..."
    }
  ]
}

For coding questions, return:
{
  "questions": [
    {
      "question_type": "coding",
      "question": "Write a function that ...",
      "options": null,
      "correct_answer": "def solution():\\n    ...",
      "explanation": "..."
    }
  ]
}

For flashcard questions, return:
{
  "questions": [
    {
      "question_type": "flashcard",
      "question": "What is ...?",
      "options": null,
      "correct_answer": "The answer is ...",
      "explanation": "..."
    }
  ]
}

For mixed type, include a mix of mcq, coding, and flashcard questions.

Rules:
- Always return valid JSON with a "questions" array
- Each question MUST have: question_type, question, correct_answer
- MCQ correct_answer must be just the letter (A, B, C, or D)
- MCQ options must start with "A) ", "B) ", "C) ", "D) "
- Generate exactly the requested number of questions
"""


class QuizService:
    def __init__(self, repo: QuizRepository):
        self.repo = repo

    async def generate_quiz(
        self, user_id: uuid.UUID, data: QuizGenerateRequest,
    ) -> QuizResponse:
        """Generate an AI quiz and store it."""
        try:
            # Generate questions via AI
            questions = await self._generate_questions(
                topic=data.topic,
                quiz_type=data.quiz_type,
                difficulty=data.difficulty,
                num_questions=data.num_questions,
            )

            title = f"{data.topic} Quiz ({data.difficulty.capitalize()})"

            quiz = await self.repo.create_quiz(
                user_id=user_id,
                title=title,
                topic=data.topic,
                quiz_type=data.quiz_type,
                difficulty=data.difficulty,
                questions=questions,
                roadmap_id=data.roadmap_id,
            )

            logger.info(
                f"Quiz generated for user {user_id}: "
                f"{len(questions)} {data.quiz_type} questions on '{data.topic}'"
            )

            return QuizResponse(
                id=quiz.id,
                title=quiz.title,
                topic=quiz.topic,
                quiz_type=quiz.quiz_type,
                difficulty=quiz.difficulty,
                total_questions=quiz.total_questions,
                created_at=quiz.created_at,
                questions=[
                    QuestionResponse(
                        id=q.id,
                        question_type=q.question_type,
                        question=q.question,
                        options=q.options,
                        order=q.order,
                    )
                    for q in quiz.questions
                ],
            )

        except AppException:
            raise
        except Exception as e:
            logger.exception(f"Quiz generation failed for {user_id}")
            raise AppException(
                f"Failed to generate quiz: {e}", status_code=502,
            )

    async def generate_quiz_for_task(
        self, user_id: uuid.UUID, task_id: uuid.UUID,
        num_questions: int, difficulty: str, quiz_type: str,
        regenerate: bool = False,
    ) -> QuizResponse:
        """Generate a quiz for a specific roadmap task/day."""
        try:
            from sqlalchemy import select
            from app.models.roadmap import RoadmapTask, RoadmapWeek, Roadmap

            # Fetch the task
            stmt = select(RoadmapTask).where(RoadmapTask.id == task_id)
            result = await self.repo.db.execute(stmt)
            task = result.scalar_one_or_none()
            if not task:
                raise AppException("Task not found", status_code=404)

            # Verify ownership via week -> roadmap -> user
            week_stmt = select(RoadmapWeek).where(RoadmapWeek.id == task.week_id)
            week_result = await self.repo.db.execute(week_stmt)
            week = week_result.scalar_one_or_none()
            if not week:
                raise AppException("Task week not found", status_code=404)

            rm_stmt = select(Roadmap).where(Roadmap.id == week.roadmap_id)
            rm_result = await self.repo.db.execute(rm_stmt)
            roadmap = rm_result.scalar_one_or_none()
            if not roadmap or str(roadmap.user_id) != str(user_id):
                raise AppException("You do not own this task", status_code=403)

            # Check cache: if quiz already exists and not regenerating
            if task.quiz_id and not regenerate:
                existing = await self.repo.get_quiz_by_id(task.quiz_id)
                if existing:
                    return QuizResponse(
                        id=existing.id,
                        title=existing.title,
                        topic=existing.topic,
                        quiz_type=existing.quiz_type,
                        difficulty=existing.difficulty,
                        total_questions=existing.total_questions,
                        created_at=existing.created_at,
                        questions=[
                            QuestionResponse(
                                id=q.id,
                                question_type=q.question_type,
                                question=q.question,
                                options=q.options,
                                order=q.order,
                            )
                            for q in existing.questions
                        ],
                    )

            # Build topic from task context
            topic = task.title
            if task.description:
                topic = f"{task.title}: {task.description[:100]}"

            # Generate quiz
            questions = await self._generate_questions(
                topic=topic,
                quiz_type=quiz_type,
                difficulty=difficulty,
                num_questions=num_questions,
            )

            title = f"{task.title} Quiz ({difficulty.capitalize()})"

            quiz = await self.repo.create_quiz(
                user_id=user_id,
                title=title,
                topic=task.title,
                quiz_type=quiz_type,
                difficulty=difficulty,
                questions=questions,
                roadmap_id=roadmap.id,
            )

            # Cache quiz_id on the task
            task.quiz_id = quiz.id
            await self.repo.db.commit()

            logger.info(
                f"Task quiz generated for task {task_id}: "
                f"{len(questions)} questions on '{task.title}'"
            )

            return QuizResponse(
                id=quiz.id,
                title=quiz.title,
                topic=quiz.topic,
                quiz_type=quiz.quiz_type,
                difficulty=quiz.difficulty,
                total_questions=quiz.total_questions,
                created_at=quiz.created_at,
                questions=[
                    QuestionResponse(
                        id=q.id,
                        question_type=q.question_type,
                        question=q.question,
                        options=q.options,
                        order=q.order,
                    )
                    for q in quiz.questions
                ],
            )

        except AppException:
            raise
        except Exception as e:
            logger.exception(f"Task quiz generation failed for {task_id}")
            raise AppException(
                f"Failed to generate task quiz: {e}", status_code=502,
            )

    async def get_quiz(
        self, user_id: uuid.UUID, quiz_id: uuid.UUID,
    ) -> QuizResponse:
        """Get a quiz with questions (without answers)."""
        try:
            quiz = await self.repo.get_quiz_by_id(quiz_id)
            if not quiz:
                raise AppException("Quiz not found", status_code=404)
            if str(quiz.user_id) != str(user_id):
                raise AppException("You do not own this quiz", status_code=403)

            return QuizResponse(
                id=quiz.id,
                title=quiz.title,
                topic=quiz.topic,
                quiz_type=quiz.quiz_type,
                difficulty=quiz.difficulty,
                total_questions=quiz.total_questions,
                created_at=quiz.created_at,
                questions=[
                    QuestionResponse(
                        id=q.id,
                        question_type=q.question_type,
                        question=q.question,
                        options=q.options,
                        order=q.order,
                    )
                    for q in quiz.questions
                ],
            )
        except AppException:
            raise
        except Exception as e:
            logger.exception(f"Failed to get quiz {quiz_id}")
            raise AppException(f"Failed to get quiz: {e}", status_code=500)

    async def submit_quiz(
        self,
        user_id: uuid.UUID,
        quiz_id: uuid.UUID,
        data: QuizSubmitRequest,
    ) -> QuizSubmitResponse:
        """Score a quiz submission and record the attempt."""
        try:
            quiz = await self.repo.get_quiz_by_id(quiz_id)
            if not quiz:
                raise AppException("Quiz not found", status_code=404)
            if str(quiz.user_id) != str(user_id):
                raise AppException("You do not own this quiz", status_code=403)

            # Build question lookup
            q_map = {str(q.id): q for q in quiz.questions}

            results = []
            score = 0
            for ans in data.answers:
                q = q_map.get(str(ans.question_id))
                if not q:
                    continue

                is_correct = self._check_answer(
                    q.question_type, ans.answer, q.correct_answer,
                )
                if is_correct:
                    score += 1

                results.append(AnswerResultItem(
                    question_id=ans.question_id,
                    user_answer=ans.answer,
                    correct_answer=q.correct_answer,
                    is_correct=is_correct,
                    explanation=q.explanation,
                ))

            total = quiz.total_questions
            percentage = round((score / total * 100) if total > 0 else 0, 1)
            xp_earned = int(percentage / 100 * XP_PER_QUIZ_MAX)

            # Record attempt
            answers_json = [
                {
                    "question_id": str(r.question_id),
                    "answer": r.user_answer,
                    "is_correct": r.is_correct,
                }
                for r in results
            ]
            await self.repo.create_attempt(
                quiz_id=quiz_id,
                user_id=user_id,
                score=score,
                total=total,
                percentage=percentage,
                answers=answers_json,
                xp_earned=xp_earned,
            )

            # Update user stats XP
            try:
                from app.repositories.progress_repository import ProgressRepository
                progress_repo = ProgressRepository(self.repo.db)
                await progress_repo.update_user_stats(
                    user_id, xp_delta=xp_earned, hours_delta=0,
                )
                await progress_repo.commit()
            except Exception:
                logger.warning(f"Failed to update XP for quiz {quiz_id}")

            logger.info(
                f"Quiz {quiz_id} submitted by {user_id}: "
                f"{score}/{total} ({percentage}%), +{xp_earned} XP"
            )

            return QuizSubmitResponse(
                quiz_id=quiz_id,
                score=score,
                total=total,
                percentage=percentage,
                xp_earned=xp_earned,
                results=results,
            )

        except AppException:
            raise
        except Exception as e:
            logger.exception(f"Quiz submission failed for {quiz_id}")
            raise AppException(
                f"Failed to submit quiz: {e}", status_code=500,
            )

    async def get_history(
        self, user_id: uuid.UUID, limit: int = 20, offset: int = 0,
    ) -> list[QuizHistoryItem]:
        """Get user's quiz attempt history."""
        try:
            limit = max(1, min(limit, 50))
            offset = max(0, offset)
            history = await self.repo.get_history(user_id, limit, offset)
            return [QuizHistoryItem(**h) for h in history]
        except Exception as e:
            logger.exception(f"Quiz history failed for {user_id}")
            raise AppException(
                f"Failed to get quiz history: {e}", status_code=500,
            )

    async def review_quiz(
        self, user_id: uuid.UUID, quiz_id: uuid.UUID,
    ) -> QuizReviewResponse:
        """Review a quiz attempt with correct answers."""
        try:
            quiz = await self.repo.get_quiz_by_id(quiz_id)
            if not quiz:
                raise AppException("Quiz not found", status_code=404)
            if str(quiz.user_id) != str(user_id):
                raise AppException("You do not own this quiz", status_code=403)

            attempt = await self.repo.get_attempt(quiz_id, user_id)
            user_answers = []
            if attempt:
                q_map = {str(q.id): q for q in quiz.questions}
                for ans in attempt.answers:
                    q = q_map.get(ans["question_id"])
                    user_answers.append(AnswerResultItem(
                        question_id=uuid.UUID(ans["question_id"]),
                        user_answer=ans["answer"],
                        correct_answer=q.correct_answer if q else "",
                        is_correct=ans["is_correct"],
                        explanation=q.explanation if q else None,
                    ))

            return QuizReviewResponse(
                quiz_id=quiz.id,
                title=quiz.title,
                topic=quiz.topic,
                score=attempt.score if attempt else 0,
                total=attempt.total if attempt else quiz.total_questions,
                percentage=attempt.percentage if attempt else 0,
                questions=[
                    QuestionDetailResponse(
                        id=q.id,
                        question_type=q.question_type,
                        question=q.question,
                        options=q.options,
                        correct_answer=q.correct_answer,
                        explanation=q.explanation,
                        order=q.order,
                    )
                    for q in quiz.questions
                ],
                user_answers=user_answers,
            )

        except AppException:
            raise
        except Exception as e:
            logger.exception(f"Quiz review failed for {quiz_id}")
            raise AppException(
                f"Failed to review quiz: {e}", status_code=500,
            )

    @staticmethod
    def _check_answer(
        question_type: str, user_answer: str, correct_answer: str,
    ) -> bool:
        """Check if an answer is correct."""
        ua = user_answer.strip().lower()
        ca = correct_answer.strip().lower()

        if question_type == "mcq":
            # For MCQ, compare just the letter
            return ua[:1] == ca[:1]
        elif question_type == "flashcard":
            # For flashcards, lenient matching
            return ua == ca or ca in ua or ua in ca
        else:
            # For coding, exact match (simplified)
            return ua == ca

    @staticmethod
    async def _generate_questions(
        topic: str,
        quiz_type: str,
        difficulty: str,
        num_questions: int,
    ) -> list[dict]:
        """Generate quiz questions via Groq AI with batching for large quizzes."""
        BATCH_SIZE = 10
        num_questions = min(num_questions, 100)

        if num_questions <= BATCH_SIZE:
            return await QuizService._generate_batch(
                topic, quiz_type, difficulty, num_questions,
            )

        # Batched generation for large quizzes
        all_questions = []
        remaining = num_questions
        batch_num = 0

        while remaining > 0:
            batch_count = min(remaining, BATCH_SIZE)
            batch_num += 1
            logger.info(
                f"Generating quiz batch {batch_num} "
                f"({batch_count} questions, {len(all_questions)} so far)"
            )
            batch = await QuizService._generate_batch(
                topic, quiz_type, difficulty, batch_count,
                batch_context=f"Batch {batch_num}, generate unique questions different from previous batches.",
            )
            all_questions.extend(batch)
            remaining -= len(batch)

        return all_questions[:num_questions]

    @staticmethod
    async def _generate_batch(
        topic: str,
        quiz_type: str,
        difficulty: str,
        num_questions: int,
        batch_context: str = "",
    ) -> list[dict]:
        """Generate a single batch of quiz questions."""
        extra = f"\n{batch_context}" if batch_context else ""
        user_prompt = f"""\
Topic: {topic}
Question type: {quiz_type}
Difficulty: {difficulty}
Number of questions: {num_questions}
{extra}
Generate exactly {num_questions} questions. Return JSON only.
"""
        last_error = None
        for attempt in range(MAX_RETRIES + 1):
            try:
                completion = client.chat.completions.create(
                    model=settings.AI_MODEL,
                    temperature=0.5,
                    max_tokens=4096,
                    messages=[
                        {"role": "system", "content": QUIZ_SYSTEM_PROMPT},
                        {"role": "user", "content": user_prompt},
                    ],
                )

                raw = completion.choices[0].message.content.strip()

                # Clean markdown wrapper if present
                if raw.startswith("```"):
                    raw = (
                        raw.replace("```json", "")
                        .replace("```", "")
                        .strip()
                    )

                parsed = json.loads(raw)
                questions = parsed.get("questions", [])

                if not questions:
                    raise Exception("AI returned no questions")

                # Validate and sanitize
                sanitized = []
                for q in questions[:num_questions]:
                    sanitized.append({
                        "question_type": q.get("question_type", quiz_type),
                        "question": q.get("question", ""),
                        "options": q.get("options"),
                        "correct_answer": q.get("correct_answer", ""),
                        "explanation": q.get("explanation", ""),
                    })

                return sanitized

            except Exception as e:
                last_error = e
                err_str = str(e)

                # Daily token quota exhausted — no point retrying
                if "rate_limit_exceeded" in err_str and "tokens per day" in err_str.lower():
                    import re
                    wait_match = re.search(r"try again in ([\d\w.]+)", err_str)
                    wait_time = wait_match.group(1) if wait_match else "a few minutes"
                    logger.warning(f"Daily token quota exhausted for quiz generation: {e}")
                    raise AppException(
                        f"Daily AI usage limit reached. Please try again in {wait_time}. "
                        f"The limit resets daily.",
                        status_code=429,
                    )

                if attempt < MAX_RETRIES:
                    logger.warning(
                        f"Quiz gen retry {attempt + 1}/{MAX_RETRIES}: {e}"
                    )

        raise AppException(
            f"Quiz generation is temporarily unavailable. Please try again shortly.",
            status_code=502,
        )

