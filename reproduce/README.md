# ChatExcel Reproduce

这是重做版的第一阶段 MVP，目标是先跑通“项目 → 多会话 → 问答”的核心闭环：

1. 上传 `.xlsx` / `.xls` / `.csv` / `.tsv` 表格文件，并将每张入库表作为一个项目
2. 左侧以可展开项目树展示项目和项目下的多个会话
3. 查看项目数据结构和样本数据
4. 每个项目下创建多个 chat 会话，保存围绕该项目的问答历史
5. 使用规则版 chat 接口进行基础自然语言查询

前端当前聚焦上传和问答，不展示 JSON 快速导入和 SQL 查询面板；相关后端接口仍保留在 `/docs` 中，方便开发调试。

默认使用 SQLite，数据库文件会生成在 `reproduce/chatexcel_reproduce.db`。后续可以通过 `.env` 的 `DATABASE_URL` 切换到 MySQL。

## 启动

```bash
cd reproduce
uv sync
uv run uvicorn app.main:app --host 0.0.0.0 --port 5930 --reload
```

打开接口文档：

```text
http://localhost:5930/docs
```

打开测试前端：

```text
http://localhost:5930/app
```

## 依赖管理

本项目使用 `uv` 管理依赖：

```bash
uv add package-name
uv remove package-name
uv sync
```

依赖声明位于 `pyproject.toml`，锁定结果位于 `uv.lock`。

项目级 `uv` 配置位于 `uv.toml`：

- 使用项目内 `.uv-cache`，避免写入用户目录缓存失败
- 使用官方 PyPI 源

本地环境变量位于 `.env`，示例配置位于 `.env.example`。

## 快速测试

导入数据：

```bash
curl -X POST http://localhost:5930/api/excel/import \
  -H 'Content-Type: application/json' \
  -d '{
    "table_name": "sales",
    "data": [
      {"日期": "2026-06-01", "产品": "A", "销售额": 1200},
      {"日期": "2026-06-02", "产品": "B", "销售额": 1800}
    ]
  }'
```

查询数据：

```bash
curl -X POST http://localhost:5930/api/excel/sql/execute \
  -H 'Content-Type: application/json' \
  -d '{"sql": "SELECT 产品, SUM(销售额) AS total FROM sales GROUP BY 产品"}'
```

上传 CSV / Excel 文件：

```bash
curl -X POST http://localhost:5930/api/excel/upload \
  -F "file=@/path/to/sales.csv" \
  -F "table_name=sales"
```

规则版 chat 查询：

```bash
curl -X POST http://localhost:5930/api/chat/query \
  -H 'Content-Type: application/json' \
  -d '{"question": "sales 有多少行？"}'

curl -X POST http://localhost:5930/api/chat/query \
  -H 'Content-Type: application/json' \
  -d '{"question": "按产品统计销售额", "table_name": "sales"}'
```
