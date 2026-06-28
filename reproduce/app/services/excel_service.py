from __future__ import annotations

import csv
import io
import re
from datetime import date, datetime, time
from decimal import Decimal
from pathlib import Path
from typing import Any

from sqlalchemy import inspect, text

from app.core.database import engine


class ExcelService:
    """Import tabular JSON data into SQL tables and inspect those tables."""

    SUPPORTED_FILE_EXTENSIONS = {".xlsx", ".xls", ".csv", ".tsv"}
    INTERNAL_TABLE_PREFIX = "__"

    @staticmethod
    def sanitize_table_name(name: str) -> str:
        clean_name = re.sub(r"[^\u4e00-\u9fa5a-zA-Z0-9_]", "_", name.strip())
        clean_name = re.sub(r"_+", "_", clean_name).strip("_")
        if clean_name and clean_name[0].isdigit():
            clean_name = f"table_{clean_name}"
        return clean_name[:64].lower()

    @staticmethod
    def sanitize_column_name(name: str | None) -> str:
        if not name:
            name = "unnamed_column"
        clean_name = re.sub(r"[^\u4e00-\u9fa5a-zA-Z0-9_]", "_", str(name).strip())
        clean_name = re.sub(r"_+", "_", clean_name).strip("_")
        if clean_name and clean_name[0].isdigit():
            clean_name = f"column_{clean_name}"
        return (clean_name or "unnamed_column")[:64]

    @staticmethod
    def infer_sql_type(values: list[Any]) -> str:
        non_empty = [
            value
            for value in values
            if value is not None and not (isinstance(value, str) and value.strip() == "")
        ]
        if not non_empty:
            return "TEXT"

        if all(isinstance(value, bool) for value in non_empty):
            return "BOOLEAN"
        if all(isinstance(value, int) and not isinstance(value, bool) for value in non_empty):
            return "INTEGER"
        if all(isinstance(value, (int, float)) and not isinstance(value, bool) for value in non_empty):
            return "REAL"

        date_pattern = re.compile(r"^\d{4}[-/]\d{1,2}[-/]\d{1,2}$")
        if all(isinstance(value, str) and date_pattern.match(value.strip()) for value in non_empty):
            return "DATE"

        return "TEXT"

    def import_json_to_table(self, table_name: str, data: list[dict[str, Any]]) -> dict[str, Any]:
        clean_table_name = self.sanitize_table_name(table_name)
        if not clean_table_name:
            raise ValueError("无效的表名")
        if not data:
            raise ValueError("数据不能为空")

        rows, columns = self._normalize_rows(data)
        if not rows:
            raise ValueError("没有有效的数据行")

        with engine.begin() as conn:
            inspector = inspect(conn)
            if not inspector.has_table(clean_table_name):
                column_defs = []
                for column in columns:
                    values = [row.get(column) for row in rows]
                    column_defs.append(f'"{column}" {self.infer_sql_type(values)}')

                create_sql = f'''
                CREATE TABLE "{clean_table_name}" (
                    "id" INTEGER PRIMARY KEY AUTOINCREMENT,
                    {", ".join(column_defs)}
                )
                '''
                conn.execute(text(create_sql))

            table_columns = [
                column["name"]
                for column in inspect(conn).get_columns(clean_table_name)
                if column["name"] != "id"
            ]

            inserted_rows = 0
            for row in rows:
                filtered_row = {key: row.get(key) for key in table_columns if key in row}
                if not filtered_row:
                    continue

                quoted_columns = ", ".join(f'"{key}"' for key in filtered_row)
                placeholders = ", ".join(f":{key}" for key in filtered_row)
                conn.execute(
                    text(f'INSERT INTO "{clean_table_name}" ({quoted_columns}) VALUES ({placeholders})'),
                    filtered_row,
                )
                inserted_rows += 1

            total_rows = self._count_rows(conn, clean_table_name)
            columns_info = self._get_columns(conn, clean_table_name)

        return {
            "table_name": clean_table_name,
            "columns": columns_info,
            "row_count": total_rows,
            "inserted_rows": inserted_rows,
            "message": f"成功导入 {inserted_rows} 行数据到表 {clean_table_name}",
        }

    def import_file_to_table(
        self,
        filename: str,
        content: bytes,
        table_name: str | None = None,
        sheet_name: str | None = None,
    ) -> dict[str, Any]:
        """Parse an uploaded spreadsheet-like file and import it into a SQL table."""
        rows = self.parse_file(filename, content, sheet_name=sheet_name)
        target_table = table_name or Path(filename).stem
        result = self.import_json_to_table(target_table, rows)
        result["message"] = f"成功从文件 {filename} 导入 {result['inserted_rows']} 行数据到表 {result['table_name']}"
        return result

    def parse_file(self, filename: str, content: bytes, sheet_name: str | None = None) -> list[dict[str, Any]]:
        extension = Path(filename).suffix.lower()
        if extension not in self.SUPPORTED_FILE_EXTENSIONS:
            supported = ", ".join(sorted(self.SUPPORTED_FILE_EXTENSIONS))
            raise ValueError(f"不支持的文件类型 {extension or '(无扩展名)'}，当前支持：{supported}")
        if not content:
            raise ValueError("上传文件不能为空")

        if extension == ".xlsx":
            return self._read_xlsx(content, sheet_name=sheet_name)
        if extension == ".xls":
            return self._read_xls(content, sheet_name=sheet_name)
        return self._read_delimited_text(content, delimiter="\t" if extension == ".tsv" else None)

    def get_table_info(self, table_name: str) -> dict[str, Any]:
        clean_table_name = self.sanitize_table_name(table_name)
        if not clean_table_name:
            raise ValueError("无效的表名")

        with engine.begin() as conn:
            inspector = inspect(conn)
            if not inspector.has_table(clean_table_name):
                raise ValueError(f"表 {clean_table_name} 不存在")

            total_rows = self._count_rows(conn, clean_table_name)
            sample_rows = conn.execute(text(f'SELECT * FROM "{clean_table_name}" LIMIT 3')).fetchall()
            sample_data = [dict(row._mapping) for row in sample_rows]

            return {
                "table_name": clean_table_name,
                "columns": self._get_columns(conn, clean_table_name),
                "row_count": total_rows,
                "sample_data": sample_data,
                "message": f"成功获取表 {clean_table_name} 的信息，共 {total_rows} 行数据",
            }

    def rename_table(self, old_table_name: str, new_table_name: str) -> dict[str, Any]:
        old_clean_name = self._resolve_existing_project_table(old_table_name)
        new_clean_name = self.sanitize_table_name(new_table_name)
        if not new_clean_name:
            raise ValueError("新项目名无效")
        if new_clean_name.startswith(self.INTERNAL_TABLE_PREFIX):
            raise ValueError("项目名不能使用系统保留前缀")
        if old_clean_name == new_clean_name:
            return {
                "success": True,
                "old_table_name": old_clean_name,
                "new_table_name": new_clean_name,
                "message": "项目名称未变化",
            }

        with engine.begin() as conn:
            inspector = inspect(conn)
            if inspector.has_table(new_clean_name):
                raise ValueError(f"项目 {new_clean_name} 已存在")

            conn.execute(
                text(
                    f"ALTER TABLE {self.quote_identifier(old_clean_name)} "
                    f"RENAME TO {self.quote_identifier(new_clean_name)}"
                )
            )

            if inspector.has_table("__chat_sessions"):
                conn.execute(
                    text('UPDATE "__chat_sessions" SET table_name = :new_name WHERE table_name = :old_name'),
                    {"old_name": old_clean_name, "new_name": new_clean_name},
                )

        return {
            "success": True,
            "old_table_name": old_clean_name,
            "new_table_name": new_clean_name,
            "message": f"已将项目 {old_clean_name} 重命名为 {new_clean_name}",
        }

    def delete_table(self, table_name: str) -> dict[str, Any]:
        clean_table_name = self._resolve_existing_project_table(table_name)

        with engine.begin() as conn:
            inspector = inspect(conn)
            session_ids: list[str] = []
            if inspector.has_table("__chat_sessions"):
                rows = conn.execute(
                    text('SELECT id FROM "__chat_sessions" WHERE table_name = :table_name'),
                    {"table_name": clean_table_name},
                ).fetchall()
                session_ids = [str(row._mapping["id"]) for row in rows]

            if session_ids and inspector.has_table("__chat_messages"):
                conn.execute(
                    text(
                        f'DELETE FROM "__chat_messages" WHERE session_id IN '
                        f'({", ".join(f":session_id_{index}" for index in range(len(session_ids)))})'
                    ),
                    {f"session_id_{index}": session_id for index, session_id in enumerate(session_ids)},
                )

            if inspector.has_table("__chat_sessions"):
                conn.execute(
                    text('DELETE FROM "__chat_sessions" WHERE table_name = :table_name'),
                    {"table_name": clean_table_name},
                )

            conn.execute(text(f"DROP TABLE {self.quote_identifier(clean_table_name)}"))

        return {
            "success": True,
            "table_name": clean_table_name,
            "message": f"已删除项目 {clean_table_name}",
        }

    def list_tables(self) -> list[str]:
        with engine.begin() as conn:
            return [
                table_name
                for table_name in inspect(conn).get_table_names()
                if not table_name.startswith(self.INTERNAL_TABLE_PREFIX)
            ]

    @staticmethod
    def quote_identifier(identifier: str) -> str:
        return f'"{identifier.replace(chr(34), chr(34) + chr(34))}"'

    def _resolve_existing_project_table(self, table_name: str) -> str:
        clean_table_name = self.sanitize_table_name(table_name)
        if not clean_table_name:
            raise ValueError("项目名无效")
        if clean_table_name.startswith(self.INTERNAL_TABLE_PREFIX):
            raise ValueError("不能操作系统内部表")

        with engine.begin() as conn:
            if not inspect(conn).has_table(clean_table_name):
                raise ValueError(f"项目 {clean_table_name} 不存在")

        return clean_table_name

    def _normalize_rows(self, data: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
        rows: list[dict[str, Any]] = []
        columns: list[str] = []

        for raw_row in data:
            if not isinstance(raw_row, dict):
                continue

            row: dict[str, Any] = {}
            for key, value in raw_row.items():
                column = self.sanitize_column_name(str(key))
                if column not in columns:
                    columns.append(column)
                row[column] = value

            if row:
                rows.append(row)

        for row in rows:
            for column in columns:
                row.setdefault(column, None)

        return rows, columns

    def _read_xlsx(self, content: bytes, sheet_name: str | None = None) -> list[dict[str, Any]]:
        from openpyxl import load_workbook

        workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        worksheet = workbook[sheet_name] if sheet_name else workbook.active
        return self._rows_to_dicts(worksheet.iter_rows(values_only=True))

    def _read_xls(self, content: bytes, sheet_name: str | None = None) -> list[dict[str, Any]]:
        import xlrd

        workbook = xlrd.open_workbook(file_contents=content)
        worksheet = workbook.sheet_by_name(sheet_name) if sheet_name else workbook.sheet_by_index(0)

        rows: list[list[Any]] = []
        for row_index in range(worksheet.nrows):
            row: list[Any] = []
            for col_index in range(worksheet.ncols):
                cell = worksheet.cell(row_index, col_index)
                value = cell.value
                if cell.ctype == xlrd.XL_CELL_DATE:
                    value = xlrd.xldate_as_datetime(value, workbook.datemode)
                row.append(value)
            rows.append(row)

        return self._rows_to_dicts(rows)

    def _read_delimited_text(self, content: bytes, delimiter: str | None = None) -> list[dict[str, Any]]:
        text = self._decode_text(content)
        sample = text[:2048]
        if delimiter is None:
            try:
                delimiter = csv.Sniffer().sniff(sample).delimiter
            except csv.Error:
                delimiter = ","

        reader = csv.reader(io.StringIO(text), delimiter=delimiter)
        return self._rows_to_dicts(reader)

    def _rows_to_dicts(self, raw_rows: Any) -> list[dict[str, Any]]:
        iterator = iter(raw_rows)
        header_values: list[Any] | None = None

        for raw_row in iterator:
            values = list(raw_row)
            if any(not self._is_blank(value) for value in values):
                header_values = values
                break

        if header_values is None:
            raise ValueError("文件中没有可读取的数据")

        headers = self._dedupe_column_names([self.sanitize_column_name(str(value)) for value in header_values])
        rows: list[dict[str, Any]] = []

        for raw_row in iterator:
            values = list(raw_row)
            if not any(not self._is_blank(value) for value in values):
                continue

            row: dict[str, Any] = {}
            for index, header in enumerate(headers):
                value = values[index] if index < len(values) else None
                row[header] = self._normalize_file_value(value)

            rows.append(row)

        if not rows:
            raise ValueError("文件中只有表头，没有可导入的数据行")

        return rows

    @staticmethod
    def _decode_text(content: bytes) -> str:
        for encoding in ("utf-8-sig", "utf-8", "gb18030"):
            try:
                return content.decode(encoding)
            except UnicodeDecodeError:
                continue
        raise ValueError("无法识别文本文件编码，请使用 UTF-8 或 GB18030 编码")

    @staticmethod
    def _dedupe_column_names(columns: list[str]) -> list[str]:
        seen: dict[str, int] = {}
        result: list[str] = []
        for index, column in enumerate(columns, start=1):
            base = column or f"column_{index}"
            count = seen.get(base, 0) + 1
            seen[base] = count
            result.append(base if count == 1 else f"{base}_{count}")
        return result

    @staticmethod
    def _is_blank(value: Any) -> bool:
        return value is None or (isinstance(value, str) and value.strip() == "")

    @classmethod
    def _normalize_file_value(cls, value: Any) -> Any:
        if cls._is_blank(value):
            return None
        if isinstance(value, datetime):
            return value.isoformat(sep=" ", timespec="seconds")
        if isinstance(value, date):
            return value.isoformat()
        if isinstance(value, time):
            return value.isoformat(timespec="seconds")
        if isinstance(value, Decimal):
            return float(value)
        if isinstance(value, str):
            stripped = value.strip()
            lowered = stripped.lower()
            if lowered in {"true", "false"}:
                return lowered == "true"
            if re.fullmatch(r"[-+]?\d+", stripped):
                try:
                    return int(stripped)
                except ValueError:
                    return stripped
            if re.fullmatch(r"[-+]?(?:\d+\.\d*|\d*\.\d+)", stripped):
                try:
                    return float(stripped)
                except ValueError:
                    return stripped
            return stripped
        return value

    @staticmethod
    def _count_rows(conn: Any, table_name: str) -> int:
        return int(conn.execute(text(f'SELECT COUNT(*) FROM "{table_name}"')).scalar_one())

    @staticmethod
    def _get_columns(conn: Any, table_name: str) -> list[dict[str, Any]]:
        return [
            {
                "name": column["name"],
                "type": str(column["type"]),
                "nullable": bool(column.get("nullable", True)),
                "primary_key": bool(column.get("primary_key", False)),
            }
            for column in inspect(conn).get_columns(table_name)
        ]
