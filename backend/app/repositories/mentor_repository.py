import uuid
from datetime import datetime, timezone

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.mentor import ChatSession, ChatMessage


class MentorRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_session(
        self, user_id: uuid.UUID, title: str | None = None,
    ) -> ChatSession:
        """Create a new chat session."""
        session = ChatSession(
            user_id=user_id,
            title=title or "New Chat",
        )
        self.db.add(session)
        await self.db.commit()
        await self.db.refresh(session)
        return session

    async def get_session(
        self, session_id: uuid.UUID,
    ) -> ChatSession | None:
        """Fetch a session with all messages eagerly loaded."""
        stmt = (
            select(ChatSession)
            .options(selectinload(ChatSession.messages))
            .where(
                ChatSession.id == session_id,
                ChatSession.is_active.is_(True),
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_sessions(
        self,
        user_id: uuid.UUID,
        limit: int = 20,
        offset: int = 0,
    ) -> list[dict]:
        """List user's chat sessions with message counts, most recent first."""
        # Subquery for message count
        msg_count_sub = (
            select(
                ChatMessage.session_id,
                func.count(ChatMessage.id).label("message_count"),
            )
            .group_by(ChatMessage.session_id)
            .subquery()
        )

        stmt = (
            select(
                ChatSession,
                func.coalesce(msg_count_sub.c.message_count, 0).label(
                    "message_count"
                ),
            )
            .outerjoin(
                msg_count_sub,
                ChatSession.id == msg_count_sub.c.session_id,
            )
            .where(
                ChatSession.user_id == user_id,
                ChatSession.is_active.is_(True),
            )
            .order_by(ChatSession.updated_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.db.execute(stmt)
        rows = result.all()

        return [
            {
                "id": session.id,
                "title": session.title,
                "is_active": session.is_active,
                "created_at": session.created_at,
                "updated_at": session.updated_at,
                "message_count": msg_count,
            }
            for session, msg_count in rows
        ]

    async def add_message(
        self,
        session_id: uuid.UUID,
        role: str,
        content: str,
    ) -> ChatMessage:
        """Add a message to a session."""
        message = ChatMessage(
            session_id=session_id,
            role=role,
            content=content,
        )
        self.db.add(message)

        # Update session's updated_at timestamp
        stmt = select(ChatSession).where(ChatSession.id == session_id)
        result = await self.db.execute(stmt)
        session = result.scalar_one_or_none()
        if session:
            session.updated_at = datetime.now(timezone.utc)

        await self.db.flush()
        return message

    async def get_recent_messages(
        self, session_id: uuid.UUID, limit: int = 20,
    ) -> list[ChatMessage]:
        """Fetch the most recent N messages for context window."""
        stmt = (
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at.desc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        messages = list(result.scalars().all())
        # Reverse to get chronological order
        messages.reverse()
        return messages

    async def delete_session(self, session_id: uuid.UUID) -> None:
        """Soft delete a session by setting is_active=False."""
        stmt = select(ChatSession).where(ChatSession.id == session_id)
        result = await self.db.execute(stmt)
        session = result.scalar_one_or_none()
        if session:
            session.is_active = False
            await self.db.commit()

    async def update_session_title(
        self, session_id: uuid.UUID, title: str,
    ) -> None:
        """Update a session's title (e.g., auto-title from first message)."""
        stmt = select(ChatSession).where(ChatSession.id == session_id)
        result = await self.db.execute(stmt)
        session = result.scalar_one_or_none()
        if session:
            session.title = title[:255]  # Truncate to column max
            await self.db.flush()

    async def get_message_count(self, session_id: uuid.UUID) -> int:
        """Get the count of messages in a session."""
        stmt = (
            select(func.count(ChatMessage.id))
            .where(ChatMessage.session_id == session_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar() or 0

    async def commit(self) -> None:
        """Commit the current transaction."""
        await self.db.commit()
