from typing import Any

from pydantic import BaseModel, Field


class ExcelDataRequest(BaseModel):
    table_name: str = Field(..., min_length=1)
    data: list[dict[str, Any]] = Field(..., min_length=1)


class ColumnInfo(BaseModel):
    name: str
    type: str
    nullable: bool = True
    primary_key: bool = False


class TableInfoResponse(BaseModel):
    table_name: str
    columns: list[ColumnInfo]
    row_count: int
    inserted_rows: int | None = None
    sample_data: list[dict[str, Any]] | None = None
    message: str


class ProjectRenameRequest(BaseModel):
    new_table_name: str = Field(..., min_length=1)


class ProjectActionResponse(BaseModel):
    success: bool
    table_name: str | None = None
    old_table_name: str | None = None
    new_table_name: str | None = None
    message: str


class SQLExecuteRequest(BaseModel):
    sql: str = Field(..., min_length=1)
    params: dict[str, Any] | None = None


class SQLExecuteResponse(BaseModel):
    success: bool
    data: list[dict[str, Any]] | None = None
    affected_rows: int | None = None
    message: str
    columns: list[str] | None = None
