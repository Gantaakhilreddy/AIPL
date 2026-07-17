import uuid
from datetime import datetime

from pydantic import BaseModel, Field, ConfigDict


class CreateSessionRequest(BaseModel):
    topic: str | None = Field(
        default=None,
        description="Session topic. Used as the session title.",
    )
    title: str | None = Field(
        default=None,
        description="Session title (alias for topic).",
    )
    initial_message: str | None = Field(
        default=None,
        description="Optional first message to send.",
    )

    @property
    def resolved_title(self) -> str:
        return self.topic or self.title or "New Chat"


class SendMessageRequest(BaseModel):
    session_id: uuid.UUID
    message: str = Field(
        ..., min_length=1, max_length=10000,
        description="The user's message to the AI mentor.",
    )


class ChatMessageResponse(BaseModel):
    id: uuid.UUID
    role: str
    content: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ChatSessionResponse(BaseModel):
    id: uuid.UUID
    title: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    message_count: int = 0

    model_config = ConfigDict(from_attributes=True)


class ChatSessionDetailResponse(BaseModel):
    id: uuid.UUID
    title: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    messages: list[ChatMessageResponse] = []

    model_config = ConfigDict(from_attributes=True)


class MentorReplyResponse(BaseModel):
    session_id: uuid.UUID
    user_message: ChatMessageResponse
    assistant_message: ChatMessageResponse
