from __future__ import annotations

import re
from typing import Any

from app.core.database import execute_sql
from app.services.conversation_service import ConversationService
from app.services.excel_service import ExcelService


class ChatService:
    """A small rule-based chat layer for the reproduce MVP."""

    def __init__(
        self,
        excel_service: ExcelService | None = None,
        conversation_service: ConversationService | None = None,
    ) -> None:
        self.excel_service = excel_service or ExcelService()
        self.conversation_service = conversation_service or ConversationService(self.excel_service)

    def answer(self, question: str, table_name: str | None = None, limit: int = 20) -> dict[str, Any]:
        normalized_question = question.strip()
        if not normalized_question:
            raise ValueError("问题不能为空")

        if self._asks_table_list(normalized_question):
            tables = self.excel_service.list_tables()
            answer = "当前还没有可分析的数据表，请先上传表格文件。" if not tables else f"当前有 {len(tables)} 张表：{', '.join(tables)}。"
            return {
                "success": True,
                "answer": answer,
                "intent": "table_list",
                "suggestions": tables,
            }

        if self._looks_like_select(normalized_question):
            return self._execute_select(normalized_question, table_name=table_name)

        resolved_table = self._resolve_table(table_name, normalized_question)
        if resolved_table is None:
            tables = self.excel_service.list_tables()
            return {
                "success": False,
                "answer": "我还不知道要分析哪张表，请在问题里写表名，或先只保留一张表再提问。",
                "intent": "clarify_table",
                "suggestions": tables,
            }

        table_info = self.excel_service.get_table_info(resolved_table)
        user_columns = [column["name"] for column in table_info["columns"] if column["name"] != "id"]

        if self._asks_columns(normalized_question):
            return {
                "success": True,
                "answer": f"表 {resolved_table} 有这些字段：{', '.join(user_columns)}。",
                "intent": "column_list",
                "table_name": resolved_table,
                "data": [{"column": column} for column in user_columns],
                "columns": ["column"],
            }

        if self._asks_row_count(normalized_question):
            sql = f"SELECT COUNT(*) AS row_count FROM {self.excel_service.quote_identifier(resolved_table)}"
            data = execute_sql(sql)
            row_count = data[0]["row_count"] if isinstance(data, list) and data else 0
            return {
                "success": True,
                "answer": f"表 {resolved_table} 共有 {row_count} 行数据。",
                "intent": "row_count",
                "table_name": resolved_table,
                "sql": sql,
                "data": data,
                "columns": ["row_count"],
            }

        if self._asks_preview(normalized_question):
            preview_limit = self._extract_limit(normalized_question, default=limit)
            sql = f"SELECT * FROM {self.excel_service.quote_identifier(resolved_table)} LIMIT {preview_limit}"
            data = execute_sql(sql)
            columns = list(data[0].keys()) if isinstance(data, list) and data else []
            return {
                "success": True,
                "answer": f"下面是表 {resolved_table} 的前 {len(data) if isinstance(data, list) else 0} 行数据。",
                "intent": "sample_data",
                "table_name": resolved_table,
                "sql": sql,
                "data": data,
                "columns": columns,
            }

        aggregate = self._build_aggregate_query(normalized_question, resolved_table, table_info)
        if aggregate is not None:
            sql, answer_prefix, intent = aggregate
            data = execute_sql(sql)
            columns = list(data[0].keys()) if isinstance(data, list) and data else []
            return {
                "success": True,
                "answer": f"{answer_prefix}，共返回 {len(data) if isinstance(data, list) else 0} 行结果。",
                "intent": intent,
                "table_name": resolved_table,
                "sql": sql,
                "data": data,
                "columns": columns,
            }

        examples = [
            f"{resolved_table} 有多少行？",
            f"{resolved_table} 有哪些字段？",
            f"预览 {resolved_table} 前 10 行",
        ]
        return {
            "success": False,
            "answer": "这个问题我暂时还只能用规则处理。你可以先问行数、字段、预览数据，或输入一条 SELECT 查询。",
            "intent": "fallback",
            "table_name": resolved_table,
            "suggestions": examples,
        }

    def answer_in_session(self, session_id: str, question: str, limit: int = 20) -> dict[str, Any]:
        session = self.conversation_service.get_session(session_id)
        self.conversation_service.add_message(session_id, "user", question)
        result = self.answer(question, table_name=session["table_name"], limit=limit)
        result["session_id"] = session_id
        self.conversation_service.add_message(session_id, "assistant", result["answer"], payload=result)
        self.conversation_service.update_session_title_from_question(session_id, question)
        return result

    def _resolve_table(self, explicit_table: str | None, question: str) -> str | None:
        tables = self.excel_service.list_tables()
        if explicit_table:
            sanitized = self.excel_service.sanitize_table_name(explicit_table)
            return sanitized if sanitized in tables else None

        for table in sorted(tables, key=len, reverse=True):
            if table in question:
                return table

        return tables[0] if len(tables) == 1 else None

    def _execute_select(self, sql: str, table_name: str | None = None) -> dict[str, Any]:
        statement = sql.strip().rstrip(";")
        if not self._looks_like_select(statement):
            raise ValueError("chat 接口只允许执行 SELECT 查询")

        data = execute_sql(statement)
        columns = list(data[0].keys()) if isinstance(data, list) and data else []
        return {
            "success": True,
            "answer": f"查询成功，返回 {len(data) if isinstance(data, list) else 0} 行数据。",
            "intent": "direct_sql",
            "table_name": table_name,
            "sql": statement,
            "data": data,
            "columns": columns,
        }

    def _build_aggregate_query(
        self,
        question: str,
        table_name: str,
        table_info: dict[str, Any],
    ) -> tuple[str, str, str] | None:
        columns = [column for column in table_info["columns"] if column["name"] != "id"]
        matched_columns = [column["name"] for column in columns if column["name"] in question]
        numeric_columns = [
            column["name"]
            for column in columns
            if any(token in str(column["type"]).upper() for token in ("INT", "REAL", "FLOAT", "DOUBLE", "NUMERIC", "DECIMAL"))
        ]

        metric = next((column for column in matched_columns if column in numeric_columns), None)
        dimension = next((column for column in matched_columns if column != metric), None)

        if any(keyword in question for keyword in ("平均", "均值", "avg", "average")) and metric:
            return self._aggregate_sql(table_name, metric, dimension, "AVG", "avg_value"), "已计算平均值", "aggregate_avg"
        if any(keyword in question for keyword in ("最大", "最高", "max")) and metric:
            return self._aggregate_sql(table_name, metric, dimension, "MAX", "max_value"), "已计算最大值", "aggregate_max"
        if any(keyword in question for keyword in ("最小", "最低", "min")) and metric:
            return self._aggregate_sql(table_name, metric, dimension, "MIN", "min_value"), "已计算最小值", "aggregate_min"

        wants_sum = any(keyword in question for keyword in ("总和", "合计", "求和", "统计", "sum", "按"))
        if wants_sum and metric:
            return self._aggregate_sql(table_name, metric, dimension, "SUM", "total"), "已完成汇总统计", "aggregate_sum"

        return None

    def _aggregate_sql(
        self,
        table_name: str,
        metric: str,
        dimension: str | None,
        function: str,
        alias: str,
    ) -> str:
        table = self.excel_service.quote_identifier(table_name)
        quoted_metric = self.excel_service.quote_identifier(metric)
        if dimension:
            quoted_dimension = self.excel_service.quote_identifier(dimension)
            return (
                f"SELECT {quoted_dimension} AS {self.excel_service.quote_identifier(dimension)}, "
                f"{function}({quoted_metric}) AS {alias} FROM {table} "
                f"GROUP BY {quoted_dimension} ORDER BY {alias} DESC"
            )
        return f"SELECT {function}({quoted_metric}) AS {alias} FROM {table}"

    @staticmethod
    def _extract_limit(question: str, default: int) -> int:
        match = re.search(r"(?:前|top|limit)\s*(\d+)", question, flags=re.IGNORECASE)
        if not match:
            return default
        return max(1, min(int(match.group(1)), 200))

    @staticmethod
    def _asks_table_list(question: str) -> bool:
        return any(keyword in question for keyword in ("有哪些表", "表列表", "所有表", "数据表"))

    @staticmethod
    def _asks_columns(question: str) -> bool:
        return any(keyword in question for keyword in ("有哪些字段", "有哪些列", "字段", "列名", "schema", "结构"))

    @staticmethod
    def _asks_row_count(question: str) -> bool:
        return any(keyword in question for keyword in ("多少行", "几行", "行数", "记录数", "count"))

    @staticmethod
    def _asks_preview(question: str) -> bool:
        return any(keyword in question for keyword in ("预览", "样本", "前", "看看", "展示", "显示"))

    @staticmethod
    def _looks_like_select(question: str) -> bool:
        return bool(re.match(r"^\s*(select|with)\b", question, flags=re.IGNORECASE))
