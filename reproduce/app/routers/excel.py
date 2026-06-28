from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.core.database import execute_sql
from app.schemas.excel import (
    ExcelDataRequest,
    ProjectActionResponse,
    ProjectRenameRequest,
    SQLExecuteRequest,
    SQLExecuteResponse,
    TableInfoResponse,
)
from app.services.excel_service import ExcelService


router = APIRouter()
excel_service = ExcelService()


@router.post("/import", response_model=TableInfoResponse)
async def import_excel_data(request: ExcelDataRequest) -> TableInfoResponse:
    try:
        return TableInfoResponse(**excel_service.import_json_to_table(request.table_name, request.data))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/upload", response_model=TableInfoResponse)
async def upload_excel_file(
    file: UploadFile = File(...),
    table_name: str | None = Form(default=None),
    sheet_name: str | None = Form(default=None),
) -> TableInfoResponse:
    try:
        content = await file.read()
        return TableInfoResponse(
            **excel_service.import_file_to_table(
                filename=file.filename or "uploaded_table",
                content=content,
                table_name=table_name,
                sheet_name=sheet_name,
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/table/{table_name}", response_model=TableInfoResponse)
async def get_table_info(table_name: str) -> TableInfoResponse:
    try:
        return TableInfoResponse(**excel_service.get_table_info(table_name))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.patch("/table/{table_name}/rename", response_model=ProjectActionResponse)
async def rename_project(table_name: str, request: ProjectRenameRequest) -> ProjectActionResponse:
    try:
        return ProjectActionResponse(**excel_service.rename_table(table_name, request.new_table_name))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/table/{table_name}", response_model=ProjectActionResponse)
async def delete_project(table_name: str) -> ProjectActionResponse:
    try:
        return ProjectActionResponse(**excel_service.delete_table(table_name))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/tables")
async def list_tables() -> dict[str, object]:
    tables = excel_service.list_tables()
    return {"success": True, "tables": tables, "count": len(tables)}


@router.post("/sql/execute", response_model=SQLExecuteResponse)
async def execute_sql_query(request: SQLExecuteRequest) -> SQLExecuteResponse:
    try:
        result = execute_sql(request.sql, request.params)
    except Exception as exc:
        return SQLExecuteResponse(success=False, message=f"执行失败: {exc}")

    if isinstance(result, list):
        columns = list(result[0].keys()) if result else []
        return SQLExecuteResponse(
            success=True,
            data=result,
            affected_rows=len(result),
            columns=columns,
            message=f"查询成功，返回 {len(result)} 行数据",
        )

    affected_rows = result.get("affected_rows", 0)
    return SQLExecuteResponse(
        success=True,
        affected_rows=affected_rows,
        message=f"执行成功，影响 {affected_rows} 行",
    )
