import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import get_settings
from app.routers import chat, excel


settings = get_settings()
BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"


class PrettyJSONResponse(JSONResponse):
    def render(self, content: object) -> bytes:
        return json.dumps(content, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")


app = FastAPI(
    title=settings.APP_NAME,
    description="ChatExcel 重做版 MVP：导入表格数据、查看表结构、执行 SQL 查询。",
    version="0.1.0",
    default_response_class=PrettyJSONResponse,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(excel.router, prefix=f"{settings.API_PREFIX}/excel", tags=["Excel"])
app.include_router(chat.router, prefix=f"{settings.API_PREFIX}/chat", tags=["Chat"])
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
async def root() -> dict[str, object]:
    return {
        "message": "ChatExcel Reproduce API",
        "docs": "/docs",
        "endpoints": {
            "import": "POST /api/excel/import",
            "table_info": "GET /api/excel/table/{table_name}",
            "execute_sql": "POST /api/excel/sql/execute",
            "list_tables": "GET /api/excel/tables",
            "upload": "POST /api/excel/upload",
            "chat": "POST /api/chat/query",
            "frontend": "GET /app",
        },
    }


@app.get("/app")
async def frontend() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "healthy", "database_url": settings.DATABASE_URL}
