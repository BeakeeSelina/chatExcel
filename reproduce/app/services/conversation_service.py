from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy import inspect, text

from app.core.database import engine
from app.services.excel_service import ExcelService


class ConversationService:
    """Persist chat sessions and messages for each table-backed project."""

    SESSIONS_TABLE = "__chat_sessions"
    MESSAGES_TABLE = "__chat_messages"

    def __init__(self, excel_service: ExcelService | None = None) -> None:
        self.excel_service = excel_service or ExcelService()
        self.ensure_schema()

    def ensure_schema(self) -> None:
        with engine.begin() as conn:
            conn.execute(
                text(
                    f"""
                    CREATE TABLE IF NOT EXISTS "{self.SESSIONS_TABLE}" (
                        "id" TEXT PRIMARY KEY,
                        "table_name" TEXT NOT NULL,
                        "title" TEXT NOT NULL,
                        "created_at" TEXT NOT NULL,
                        "updated_at" TEXT NOT NULL
                    )
                    """
                )
            )
            conn.execute(
                text(
                    f"""
                    CREATE TABLE IF NOT EXISTS "{self.MESSAGES_TABLE}" (
                        "id" TEXT PRIMARY KEY,
                        "session_id" TEXT NOT NULL,
                        "role" TEXT NOT NULL,
                        "content" TEXT NOT NULL,
                        "payload" TEXT,
                        "created_at" TEXT NOT NULL
                    )
                    """
                )
            )

    def list_sessions(self, table_name: str) -> list[dict[str, Any]]:
        clean_table_name = self._resolve_project_table(table_name)
        with engine.begin() as conn:
            rows = conn.execute(
                text(
                    f"""
                    SELECT s.*,
                           COUNT(m.id) AS message_count
                    FROM "{self.SESSIONS_TABLE}" s
                    LEFT JOIN "{self.MESSAGES_TABLE}" m ON m.session_id = s.id
                    WHERE s.table_name = :table_name
                    GROUP BY s.id
                    ORDER BY s.updated_at DESC
                    """
                ),
                {"table_name": clean_table_name},
            ).fetchall()
            return [dict(row._mapping) for row in rows]

    def create_session(self, table_name: str, title: str | None = None) -> dict[str, Any]:
        clean_table_name = self._resolve_project_table(table_name)
        now = self._now()
        session = {
            "id": uuid4().hex,
            "table_name": clean_table_name,
            "title": title.strip() if title and title.strip() else f"新会话 {now[5:16].replace('T', ' ')}",
            "created_at": now,
            "updated_at": now,
            "message_count": 0,
        }
        with engine.begin() as conn:
            conn.execute(
                text(
                    f"""
                    INSERT INTO "{self.SESSIONS_TABLE}" (id, table_name, title, created_at, updated_at)
                    VALUES (:id, :table_name, :title, :created_at, :updated_at)
                    """
                ),
                session,
            )
        return session

    def get_session(self, session_id: str) -> dict[str, Any]:
        with engine.begin() as conn:
            row = conn.execute(
                text(f'SELECT * FROM "{self.SESSIONS_TABLE}" WHERE id = :id'),
                {"id": session_id},
            ).fetchone()

        if row is None:
            raise ValueError("会话不存在")
        return dict(row._mapping)

    def get_session_with_messages(self, session_id: str) -> dict[str, Any]:
        session = self.get_session(session_id)
        session["messages"] = self.list_messages(session_id)
        return session

    def list_messages(self, session_id: str) -> list[dict[str, Any]]:
        self.get_session(session_id)
        with engine.begin() as conn:
            rows = conn.execute(
                text(
                    f"""
                    SELECT *
                    FROM "{self.MESSAGES_TABLE}"
                    WHERE session_id = :session_id
                    ORDER BY created_at ASC
                    """
                ),
                {"session_id": session_id},
            ).fetchall()

        messages: list[dict[str, Any]] = []
        for row in rows:
            message = dict(row._mapping)
            if message.get("payload"):
                try:
                    message["payload"] = json.loads(message["payload"])
                except json.JSONDecodeError:
                    message["payload"] = None
            messages.append(message)
        return messages

    def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        self.get_session(session_id)
        now = self._now()
        message = {
            "id": uuid4().hex,
            "session_id": session_id,
            "role": role,
            "content": content,
            "payload": json.dumps(payload, ensure_ascii=False) if payload is not None else None,
            "created_at": now,
        }

        with engine.begin() as conn:
            conn.execute(
                text(
                    f"""
                    INSERT INTO "{self.MESSAGES_TABLE}" (id, session_id, role, content, payload, created_at)
                    VALUES (:id, :session_id, :role, :content, :payload, :created_at)
                    """
                ),
                message,
            )
            conn.execute(
                text(f'UPDATE "{self.SESSIONS_TABLE}" SET updated_at = :updated_at WHERE id = :id'),
                {"id": session_id, "updated_at": now},
            )

        if message["payload"]:
            message["payload"] = payload
        return message

    def update_session_title_from_question(self, session_id: str, question: str) -> None:
        session = self.get_session(session_id)
        if not session["title"].startswith("新会话"):
            return

        compact = " ".join(question.strip().split())
        if not compact:
            return

        title = compact[:24]
        with engine.begin() as conn:
            conn.execute(
                text(f'UPDATE "{self.SESSIONS_TABLE}" SET title = :title WHERE id = :id'),
                {"id": session_id, "title": title},
            )

    def _resolve_project_table(self, table_name: str) -> str:
        clean_table_name = self.excel_service.sanitize_table_name(table_name)
        if not clean_table_name:
            raise ValueError("项目表名无效")

        with engine.begin() as conn:
            if not inspect(conn).has_table(clean_table_name) or clean_table_name.startswith(ExcelService.INTERNAL_TABLE_PREFIX):
                raise ValueError(f"项目 {clean_table_name} 不存在")

        return clean_table_name

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat(timespec="seconds")
