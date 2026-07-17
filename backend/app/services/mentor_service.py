import asyncio
import re
import uuid

from groq import Groq

from app.core.config import settings
from app.core.exceptions import AppException
from app.core.logging import logger
from app.repositories.mentor_repository import MentorRepository
from app.schemas.mentor import (
    ChatMessageResponse,
    ChatSessionResponse,
    ChatSessionDetailResponse,
    MentorReplyResponse,
)

client = Groq(api_key=settings.GROQ_API_KEY)

MENTOR_SYSTEM_PROMPT = """\
You are an expert programming mentor and coding assistant on the AI Roadmap Platform.

Your capabilities:
- Answer programming questions clearly and accurately
- Explain complex concepts with simple analogies
- Generate working code examples in any language
- Debug code: identify issues and provide fixes
- Review projects: suggest improvements and best practices
- Provide interview preparation guidance and mock questions

Guidelines:
- Be concise but thorough
- Use code blocks with language tags for code
- Format responses in markdown
- Be encouraging and supportive
- If you're unsure, say so honestly
- When debugging, explain WHY the bug occurs, not just the fix
"""

MAX_RETRIES = 2


class MentorService:
    def __init__(self, repo: MentorRepository):
        self.repo = repo

    async def create_session(
        self, user_id: uuid.UUID, title: str | None = None,
    ) -> ChatSessionResponse:
        """Create a new chat session."""
        try:
            session = await self.repo.create_session(user_id, title)
            return ChatSessionResponse(
                id=session.id,
                title=session.title,
                is_active=session.is_active,
                created_at=session.created_at,
                updated_at=session.updated_at,
                message_count=0,
            )
        except Exception as e:
            logger.exception(f"Failed to create chat session for user {user_id}")
            raise AppException(
                f"Failed to create chat session: {e}", status_code=500,
            )

    async def send_message(
        self,
        user_id: uuid.UUID,
        session_id: uuid.UUID,
        message: str,
    ) -> MentorReplyResponse:
        """Send a user message and get an AI response."""
        try:
            # 1. Verify session exists and user owns it
            session = await self.repo.get_session(session_id)
            if not session:
                raise AppException("Chat session not found", status_code=404)
            if str(session.user_id) != str(user_id):
                raise AppException(
                    "You do not own this chat session", status_code=403,
                )

            # 2. Save user message
            user_msg = await self.repo.add_message(
                session_id, role="user", content=message,
            )

            # 3. Check if this is the first message → auto-title
            msg_count = await self.repo.get_message_count(session_id)
            if msg_count == 1:  # Just the user message we added
                auto_title = self._generate_title(message)
                await self.repo.update_session_title(session_id, auto_title)

            # 4. Fetch recent messages for context
            recent = await self.repo.get_recent_messages(
                session_id, limit=settings.MENTOR_MAX_HISTORY,
            )

            # 5. Build messages for Groq
            groq_messages = [
                {"role": "system", "content": MENTOR_SYSTEM_PROMPT},
            ]
            for msg in recent:
                groq_messages.append({
                    "role": msg.role,
                    "content": msg.content,
                })

            # 6. Call Groq API with retries
            ai_response = await self._call_groq(groq_messages)

            # 7. Save assistant response
            assistant_msg = await self.repo.add_message(
                session_id, role="assistant", content=ai_response,
            )

            await self.repo.commit()

            logger.info(
                f"Mentor reply for session {session_id}, "
                f"user msg len={len(message)}, "
                f"ai reply len={len(ai_response)}"
            )

            return MentorReplyResponse(
                session_id=session_id,
                user_message=ChatMessageResponse(
                    id=user_msg.id,
                    role=user_msg.role,
                    content=user_msg.content,
                    created_at=user_msg.created_at,
                ),
                assistant_message=ChatMessageResponse(
                    id=assistant_msg.id,
                    role=assistant_msg.role,
                    content=assistant_msg.content,
                    created_at=assistant_msg.created_at,
                ),
            )

        except AppException:
            raise
        except Exception as e:
            logger.exception(f"Mentor send_message failed for session {session_id}")
            raise AppException(
                f"Failed to get mentor response: {e}", status_code=502,
            )

    async def get_session(
        self, user_id: uuid.UUID, session_id: uuid.UUID,
    ) -> ChatSessionDetailResponse:
        """Get a session with all its messages."""
        try:
            session = await self.repo.get_session(session_id)
            if not session:
                raise AppException("Chat session not found", status_code=404)
            if str(session.user_id) != str(user_id):
                raise AppException(
                    "You do not own this chat session", status_code=403,
                )

            return ChatSessionDetailResponse(
                id=session.id,
                title=session.title,
                is_active=session.is_active,
                created_at=session.created_at,
                updated_at=session.updated_at,
                messages=[
                    ChatMessageResponse(
                        id=msg.id,
                        role=msg.role,
                        content=msg.content,
                        created_at=msg.created_at,
                    )
                    for msg in session.messages
                ],
            )
        except AppException:
            raise
        except Exception as e:
            logger.exception(f"Failed to get session {session_id}")
            raise AppException(
                f"Failed to get chat session: {e}", status_code=500,
            )

    async def list_sessions(
        self,
        user_id: uuid.UUID,
        limit: int = 20,
        offset: int = 0,
    ) -> list[ChatSessionResponse]:
        """List user's chat sessions."""
        try:
            limit = max(1, min(limit, 50))
            offset = max(0, offset)
            sessions = await self.repo.list_sessions(user_id, limit, offset)
            return [ChatSessionResponse(**s) for s in sessions]
        except Exception as e:
            logger.exception(f"Failed to list sessions for user {user_id}")
            raise AppException(
                f"Failed to list sessions: {e}", status_code=500,
            )

    async def delete_session(
        self, user_id: uuid.UUID, session_id: uuid.UUID,
    ) -> None:
        """Soft-delete a chat session."""
        try:
            session = await self.repo.get_session(session_id)
            if not session:
                raise AppException("Chat session not found", status_code=404)
            if str(session.user_id) != str(user_id):
                raise AppException(
                    "You do not own this chat session", status_code=403,
                )
            await self.repo.delete_session(session_id)
            logger.info(f"Session {session_id} deleted by user {user_id}")
        except AppException:
            raise
        except Exception as e:
            logger.exception(f"Failed to delete session {session_id}")
            raise AppException(
                f"Failed to delete session: {e}", status_code=500,
            )

    @staticmethod
    def _generate_title(message: str) -> str:
        """Generate a short title from the first user message."""
        # Take the first sentence or first 60 chars
        clean = message.strip().replace("\n", " ")
        if len(clean) <= 60:
            return clean
        # Try to cut at a word boundary
        truncated = clean[:60]
        last_space = truncated.rfind(" ")
        if last_space > 30:
            return truncated[:last_space] + "..."
        return truncated + "..."

    @staticmethod
    async def _call_groq(messages: list[dict]) -> str:
        """Call the Groq API with retries and rate-limit handling."""
        last_error = None
        for attempt in range(MAX_RETRIES + 1):
            try:
                completion = client.chat.completions.create(
                    model=settings.MENTOR_MODEL,
                    temperature=0.7,
                    max_tokens=4096,
                    messages=messages,
                )
                content = completion.choices[0].message.content
                if not content or not content.strip():
                    raise Exception("Empty response from AI")
                return content.strip()
            except Exception as e:
                last_error = e
                err_str = str(e)

                # Detect daily token quota exhaustion (not retryable)
                if "rate_limit_exceeded" in err_str and "tokens per day" in err_str.lower():
                    # Extract wait time from message like "Please try again in 22m14.88s"
                    wait_match = re.search(r"try again in ([\d\w.]+)", err_str)
                    wait_time = wait_match.group(1) if wait_match else "a few minutes"
                    logger.warning(f"Daily token quota exhausted: {e}")
                    raise AppException(
                        f"Daily AI usage limit reached. Please try again in {wait_time}. "
                        f"The limit resets daily.",
                        status_code=429,
                    )

                # Transient rate limit — retry with backoff
                if "429" in err_str or "rate" in err_str.lower():
                    delay = min(5 * (2 ** attempt), 60)
                    logger.warning(
                        f"Mentor rate limited (attempt {attempt + 1}/{MAX_RETRIES + 1}): {e}. "
                        f"Retrying in {delay}s..."
                    )
                    if attempt < MAX_RETRIES:
                        await asyncio.sleep(delay)
                    continue

                # Other errors
                logger.warning(f"Mentor Groq retry {attempt + 1}/{MAX_RETRIES + 1}: {e}")
                if attempt < MAX_RETRIES:
                    await asyncio.sleep(2 ** attempt)

        raise AppException(
            f"AI mentor is temporarily unavailable. Please try again shortly.",
            status_code=502,
        )
