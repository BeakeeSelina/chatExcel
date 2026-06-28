# ChatExcel

Conversational Excel 分析平台 — 通过自然语言对话实现 Excel 数据查询、图表生成与自动化分析。

---

## 项目概览

ChatExcel 是一个**全栈对话式 Excel 分析工具**，支持多轮对话、图表生成、文件管理与组织级数据隔离。用户以自然语言提问，系统理解意图后自动构造 SQL、执行业务逻辑并返回结果或可视化图表。

```
前端  chatexcel-auth-file-manager   →   React 19 + TypeScript + Vite + Tailwind CSS 4
后端  chatExcel-Langchain9.5        →   FastAPI + SQLAlchemy + MySQL + Redis + MinIO
LLM   阿里云百炼 DashScope / Qwen   →   GPT-4 级别多模态/文本模型
```

---

## 技术栈

### 前端

| 类别 | 技术 |
|------|------|
| 框架 | React 19 + TypeScript 5 |
| 构建 | Vite 6 |
| 样式 | Tailwind CSS 4 |
| 图表 | ECharts (`echarts-for-react`) |
| 图标 | lucide-react |
| HTTP | Axios |
| 国际化 | i18next + react-i18next |
| 动画 | motion |
| Excel 解析 | xlsx |

### 后端

| 类别 | 技术 |
|------|------|
| Web 框架 | FastAPI |
| ORM | SQLAlchemy 2.0 |
| 数据库 | MySQL |
| 缓存/队列 | Redis |
| 对象存储 | MinIO (S3 兼容) |
| LLM | 阿里云百炼 DashScope / Qwen |
| 异步任务 | APScheduler (Scheduler + Worker) |
| 中文 NLP | jieba (分词) + pycorrector (纠错) |
| 测试 | pytest + pytest-asyncio + pytest-cov |

---

## 目录结构

```
langchain-excel/
├── chatexcel-auth-file-manager/     # 前端（React 19）
│   ├── src/
│   │   ├── api/                     # API 调用模块（auth, file-manager, admin, langchain）
│   │   ├── components/
│   │   │   ├── auth/                 # 认证组件（预留）
│   │   │   ├── file-manager/         # 文件管理器（上传、表管理、队列状态）
│   │   │   ├── admin/                # 管理后台（Replay、Trace、通知配置）
│   │   │   └── dashboard/            # 仪表盘（侧边栏、Header、分析面板、工作区）
│   │   ├── context/                 # AuthContext 认证状态管理
│   │   ├── features/
│   │   │   └── chatTimeline/         # SSE 流式聊天（气泡、Composer、SSE Reducer）
│   │   ├── pages/                   # Login 登录/注册页
│   │   ├── types/                   # TypeScript 类型定义
│   │   └── utils/                   # 聊天工具、Excel 工具函数
│   ├── index.html
│   ├── package.json
│   ├── vite.config.ts
│   └── tsconfig.json
│
└── chatExcel-Langchain9.5/          # 后端（FastAPI）
        ├── app/
        │   ├── main.py               # FastAPI 入口
        │   ├── config.py             # 配置管理（pydantic-settings）
        │   ├── core/                 # 核心模块
        │   │   ├── auth.py           # 认证鉴权
        │   │   ├── database.py       # MySQL 连接（SQLAlchemy）
        │   │   ├── redis_client.py  # Redis 连接
        │   │   ├── minio_client.py  # MinIO 对象存储
        │   │   ├── llm_client.py    # DashScope LLM 调用
        │   │   ├── worker.py        # 异步 Worker
        │   │   ├── scheduler.py     # APScheduler 调度器
        │   │   ├── task_queue.py    # 任务队列
        │   │   ├── notification.py  # 通知服务
        │   │   └── logging_config.py
        │   ├── routers/              # API 路由
        │   │   ├── auth.py          # 认证（登录/注册/登出）
        │   │   ├── chat.py          # 对话（流式 SSE 问答）
        │   │   ├── excel.py         # Excel（上传/表注册/Schema）
        │   │   ├── part_club.py     # 飞书 LSP 集成
        │   │   └── admin.py         # 管理后台 API
        │   ├── schemas/              # Pydantic 请求/响应模型
        │   ├── services/             # 业务逻辑层
        │   │   ├── chat_planner.py      # 对话规划（Planner）
        │   │   ├── chat_executor.py     # 对话执行（Executor）
        │   │   ├── intent_classifier.py # 意图分类
        │   │   ├── sql_builder.py       # SQL 自动构造
        │   │   ├── chart_generator.py   # 图表生成
        │   │   ├── excel_service.py     # Excel 处理服务
        │   │   ├── guided_analysis_builder.py # 引导式分析
        │   │   ├── conversation_memory.py    # 会话记忆
        │   │   ├── question_corrector.py    # 中文纠错
        │   │   └── history_match_service.py # 历史意图匹配
        │   ├── templates/admin/      # Jinja2 管理后台模板
        │   └── static/admin/         # 管理后台静态资源
        ├── tests/                    # 测试用例
        ├── logs/                     # 日志目录
        ├── uploads/                  # 上传文件目录
        ├── requirements.txt
        ├── pytest.ini
        ├── start.sh                  # 启动脚本
        └── README.md
```

---

## 本版本更新内容

### 1. 对话式文件选择

用户上传文件或选择已有文件均通过对话形式完成，无需跳转页面。系统支持**多表联合分析**，用户可以在对话中指定多个表格进行关联查询，对话上下文自动记录当前选中的文件及其分析状态。

**核心能力：**

- 上传新文件后自动进入对话分析流程
- 历史文件可直接在对话中选择复用
- 多表联合：支持在一次对话中指定多个表格进行 JOIN 分析

### 2. 三步引导式分析流程

系统通过三个步骤引导用户完成规范的需求描述，确保分析意图清晰准确：

```text
Step 1 - 选择分析表格：用户描述想要分析的数据范围，系统识别并列出候选表格
   ↓ (用户确认 / 修改)
Step 2 - 选择分析维度：系统根据表格字段，引导用户选择要分析的列（维度、指标）
   ↓ (用户确认 / 修改)
Step 3 - 选择分析方式：系统推荐合适的分析方式（汇总统计、趋势分析、对比分析等）
   ↓ (用户确认后执行)
   ↓ (可返回上一步重新选择)
```

**流程特点：**

- 每一步均可返回重新选择
- **智能变更识别**：自动检测用户在后续对话中更换表格、更换列、更换分析方式等操作，并重新引导对应步骤
- 支持跳过直接输入自然语言需求，系统自动推断

### 3. 历史匹配与追问优化

**意图匹配优化：**
- 历史意图匹配仅保留 `last_intent`，避免多重历史意图干扰当前分析
- 有效解决历史意图残留导致的分析方向偏离问题

**追问逻辑增强：**
- 当分析结果未生成图表时，用户可追问"转为图表"或"用图表展示"，系统自动将已有分析结果转换为可视化图表
- 支持连续追问，可逐步细化分析维度并实时更新图表

---

## 核心功能

### 1. 认证与权限

- 用户注册 / 登录 / 登出（HttpOnly Session Cookie）
- 基于组织（Organization）与角色（User / Manager）的数据隔离
- 管理后台访问控制

### 2. Excel 文件管理

- 支持上传 `.xlsx` / `.xls` / `.csv` 文件
- 表资源注册与元数据管理
- 表结构（Schema）查询与描述保存
- 文件列表与状态监控

### 3. 对话式数据分析（核心）

- **SSE 流式响应**，打字机效果逐字输出
- **多轮对话**，支持上下文记忆
- **意图识别**：自动分类用户问题是"查询统计"还是"生成图表"等
- **Planner → Executor 架构**：
  - `chat_planner`：规划执行步骤（inspect_schema / build_sql / execute_sql / generate_chart / summarize）
  - `chat_executor`：按计划顺序执行，返回结构化结果
- 支持中文 NLP 纠错（pycorrector）

### 4. 图表生成

- 自动识别需要可视化的场景
- 调用 `chart_generator` 生成 ECharts 图表配置
- 支持折线图、柱状图、饼图等常用图表

### 5. 飞书集成（PartClub LSP）

- 飞书在线表格同步
- 基于 LSP 协议的实时数据对接

### 6. 管理后台

- 用户 / 组织管理
- 操作 Replay 与 Trace 追踪
- 通知配置
- 系统监控

### 7. 异步任务

- `Worker` + `Scheduler` 处理异步上传和同步任务
- Redis 任务队列

---

## API 概览

> 基础路径：`/api`，后端端口默认 **5930**

| 模块 | 方法 | 路径 | 描述 |
|------|------|------|------|
| 认证 | POST | `/api/auth/login` | 用户登录 |
| 认证 | POST | `/api/auth/register` | 用户注册 |
| 认证 | POST | `/api/auth/logout` | 登出 |
| 认证 | GET | `/api/auth/me` | 获取当前用户信息 |
| Excel | POST | `/api/excel/upload` | 上传 Excel/CSV 文件 |
| Excel | GET | `/api/excel/files` | 获取文件列表 |
| Excel | GET | `/api/excel/schema/{file_id}` | 查询表结构 |
| Chat | POST | `/api/chat/query` | 发送对话（SSE 流式响应） |
| Chat | GET | `/api/chat/history/{conversation_id}` | 获取历史记录 |
| 管理 | `*` | `/admin/*` | 管理后台路由 |

---

## 本地启动

### 前置依赖

```bash
# Docker 启动基础设施
docker compose up -d mysql redis minio
```

### 后端

```bash
cd chatExcel-Langchain9.5

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env，填入 MySQL / Redis / MinIO / DashScope 等配置

# 启动服务
bash start.sh
# 或手动启动
uvicorn app.main:app --host 0.0.0.0 --port 5930 --reload
```

> **关键环境变量默认值：**
> ```
> SERVER_PORT=5930
> API_PREFIX=/api
> MYSQL_HOST=localhost
> MYSQL_PORT=4408
> REDIS_HOST=localhost
> REDIS_PORT=6382
> MINIO_ENDPOINT=localhost:9002
> CORS_ALLOW_ORIGINS=http://localhost:1234
> ```

### 前端

```bash
cd chatexcel-auth-file-manager

# 安装依赖
npm install

# 开发模式启动（端口 1234）
npm run dev

# 生产构建
npm run build
```

### 访问地址

| 服务 | 地址 |
|------|------|
| 前端 | http://localhost:1234 |
| 后端 API | http://localhost:5930/api |
| 管理后台 | http://localhost:5930/admin |

---

## 测试

### 后端测试

```bash
cd chatExcel-Langchain9.5

# 运行所有测试（含覆盖率）
pytest

# 运行指定模块测试
pytest tests/test_chat.py -v

# 带覆盖率报告
pytest --cov=app --cov-report=html
```

### 前端类型检查

```bash
cd chatexcel-auth-file-manager
npm run lint
```

---

## 主要依赖版本

### 后端

```
fastapi>=0.109.0
uvicorn>=0.27.0
sqlalchemy>=2.0.25
pymysql>=1.1.0
pandas>=2.2.0
openpyxl>=3.1.2
redis>=5.0.0
minio>=7.2.0
APScheduler>=3.10.0
pycorrector>=0.4.0
jieba>=0.42.1
pytest>=8.0.0
```

### 前端

```
react@19.0.0
typescript@~5.8.2
vite@^6.2.0
tailwindcss@^4.1.14
echarts-for-react@^3.0.6
i18next@^26.0.4
lucide-react@^0.546.0
xlsx@^0.18.5
```