from fastapi import APIRouter, HTTPException

from app.schemas.chat import (
    ChatQueryRequest,
    ChatQueryResponse,
    ChatSessionCreateRequest,
    ChatSessionDetail,
    ChatSessionSummary,
)
from app.services.chat_service import ChatService
from app.services.conversation_service import ConversationService


router = APIRouter()
conversation_service = ConversationService()
chat_service = ChatService(conversation_service=conversation_service)


@router.post("/query", response_model=ChatQueryResponse)
async def query_chat(request: ChatQueryRequest) -> ChatQueryResponse:
    try:
        if request.session_id:
            return ChatQueryResponse(**chat_service.answer_in_session(request.session_id, request.question, request.limit))
        return ChatQueryResponse(**chat_service.answer(request.question, request.table_name, request.limit))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/projects/{table_name}/sessions", response_model=list[ChatSessionSummary])
async def list_project_sessions(table_name: str) -> list[ChatSessionSummary]:
    try:
        return [ChatSessionSummary(**session) for session in conversation_service.list_sessions(table_name)]
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/projects/{table_name}/sessions", response_model=ChatSessionSummary)
async def create_project_session(table_name: str, request: ChatSessionCreateRequest) -> ChatSessionSummary:
    try:
        return ChatSessionSummary(**conversation_service.create_session(table_name, request.title))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/sessions/{session_id}", response_model=ChatSessionDetail)
async def get_session(session_id: str) -> ChatSessionDetail:
    try:
        session = conversation_service.get_session_with_messages(session_id)
        session["message_count"] = len(session["messages"])
        return ChatSessionDetail(**session)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/sessions/{session_id}/query", response_model=ChatQueryResponse)
async def query_session(session_id: str, request: ChatQueryRequest) -> ChatQueryResponse:
    try:
        return ChatQueryResponse(**chat_service.answer_in_session(session_id, request.question, request.limit))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
