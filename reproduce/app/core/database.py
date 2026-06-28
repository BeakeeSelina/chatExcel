from typing import Any

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Result

from app.core.config import get_settings


settings = get_settings()

connect_args: dict[str, Any] = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args["check_same_thread"] = False

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
    echo=False,
)


def execute_sql(sql: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]] | dict[str, int]:
    """Execute one SQL statement and return rows or affected row count."""
    statement = sql.strip()
    if not statement:
        raise ValueError("SQL 不能为空")

    with engine.begin() as conn:
        result: Result[Any] = conn.execute(text(statement), params or {})

        if result.returns_rows:
            return [dict(row._mapping) for row in result.fetchall()]

        return {"affected_rows": result.rowcount if result.rowcount >= 0 else 0}
