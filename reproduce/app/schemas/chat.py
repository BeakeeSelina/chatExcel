from typing import Any

from pydantic import BaseModel, Field


class ChatQueryRequest(BaseModel):
    question: str = Field(..., min_length=1)
    table_name: str | None = None
    session_id: str | None = None
    limit: int = Field(default=20, ge=1, le=200)


class ChatQueryResponse(BaseModel):
    success: bool
    answer: str
    intent: str
    table_name: str | None = None
    session_id: str | None = None
    sql: str | None = None
    data: list[dict[str, Any]] | None = None
    columns: list[str] | None = None
    suggestions: list[str] | None = None


class ChatSessionCreateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=80)


class ChatSessionSummary(BaseModel):
    id: str
    table_name: str
    title: str
    created_at: str
    updated_at: str
    message_count: int = 0


class ChatMessage(BaseModel):
    id: str
    session_id: str
    role: str
    content: str
    payload: dict[str, Any] | None = None
    created_at: str


class ChatSessionDetail(ChatSessionSummary):
    messages: list[ChatMessage] = []
