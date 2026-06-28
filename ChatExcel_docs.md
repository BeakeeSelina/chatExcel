# ChatExcel 项目文档

## 项目概述

ChatExcel 是一个基于自然语言对话的智能 Excel 分析平台，用户可以通过日常语言与 Excel 数据进行交互，实现数据查询、分析和可视化，而无需掌握 SQL 或编程技能。

### 技术架构

```
langchain-excel/
├── chatExcel-Langchain-backup/     # FastAPI 后端
├── chatExcel-Langchain-front/       # React 19 前端
├── deploy/                          # Docker 部署配置
└── data/                            # 测试数据
```

**后端技术栈**: FastAPI + Pydantic v2 + MySQL + Redis + MinIO + DashScope LLM
**前端技术栈**: React 19 + TypeScript + Tailwind CSS + ECharts + Vite

---

## 一、对话系统

### 1.1 系统架构

对话系统是 ChatExcel 的核心模块，负责处理用户自然语言输入并生成相应的数据分析和回复。整个流程分为以下几个关键阶段：

```
用户输入 → 意图识别 → 执行计划生成 → 工具执行 → SSE流式输出
```

**核心服务位置**: `chatExcel-Langchain-backup/app/services/chat_runtime/`

### 1.2 意图识别与分类

**文件**: `app/services/intent_classifier.py`

系统使用小型 LLM 模型对用户输入进行分类，识别以下意图类型：

| 意图类型 | 说明 |
|---------|------|
| `row_count` | 询问数据行数 |
| `column_list` | 列出表格列名 |
| `direct_query` | 直接数据查询 |
| `trend` | 趋势分析 |
| `anomaly` | 异常检测 |
| `follow_up` | 追问/延续对话 |
| `chart` | 生成图表 |
| `clarify` | 需要澄清 |

**意图识别服务**: `app/services/intent_recognition_service.py`

- 中文拼写纠错：基于 `pycorrector` 库进行拼写检查和纠正
- 分词处理：使用 `jieba` 进行中文分词
- 字段匹配：将用户提到的字段名与实际表格列名进行映射

### 1.3 执行计划生成器 (Planner)

**文件**: `app/services/chat_planner.py`

Planner 是对话系统的决策中心，根据用户意图生成执行计划 `ChatExecutionPlan`。

#### 执行动作类型

| 动作 | 说明 |
|------|------|
| `inspect_schema` | 检索表结构信息 |
| `clarify` | 发起澄清流程 |
| `sample_data` | 采样数据预览 |
| `build_sql` | 构建 SQL 语句 |
| `execute_sql` | 执行 SQL 查询 |
| `generate_chart` | 生成图表配置 |
| `summarize` | 结果总结 |
| `fallback_answer` | 无法处理时的回复 |

#### 目标类型

| 目标类型 | 说明 |
|---------|------|
| `trend_analysis` | 趋势分析 |
| `anomaly_scan` | 异常扫描 |
| `direct_query` | 直接查询 |
| `follow_up` | 追问处理 |
| `guided_analysis` | 引导式分析 |

#### 规则匹配器

**文件**: `app/services/planner_rule_matcher.py`

系统内置规则引擎，根据预定义模式匹配意图类型：

- SQL 执行场景：直接查询、数据统计、筛选条件
- 图表生成场景：趋势图表、对比图表、分布图表
- 澄清场景：多表选择、列选择、分析方式选择

### 1.4 执行器 (Executor)

**文件**: `app/services/chat_executor.py`

Executor 负责执行 Planner 生成的计划，通过工具注册表调用相应的工具。

#### 工具注册表

**目录**: `app/services/tools/`

| 工具 | 说明 |
|------|------|
| `sql_tool` | SQL 构建与执行 |
| `chart_tool` | ECharts 图表生成 |
| `schema_tool` | 表结构查询 |
| `response_tool` | 自然语言回复生成 |

#### 执行流程

1. 遍历计划中的动作序列
2. 根据动作类型从注册表获取对应工具
3. 工具执行并返回结果
4. 失败处理：记录错误，尝试降级方案
5. SSE 流式输出中间结果

### 1.5 运行时编排器 (Orchestrator)

**文件**: `app/services/chat_runtime/orchestrator.py`

Orchestrator 是对话系统的核心调度器，管理整个对话流程。

#### 三步引导流程

系统采用"表格 → 列 → 分析方式"的三步引导模式：

```
Step 1: 用户选择目标表格
Step 2: 用户选择需要分析的列
Step 3: 用户选择分析方式（趋势/对比/汇总等）
```

#### 核心方法

- `prepare_turn()`: 准备对话轮次，加载会话状态
- `detect_change_intent()`: 检测用户是否改变了表格/列/分析方式
- `resolve_turn_input()`: 解析用户的选择输入
- `execute_turn()`: 执行对话轮次

#### 会话策略管理

**文件**: `app/services/chat_runtime/session_policy.py`

- 管理待澄清状态 `pending_clarify`
- 解析用户的选择并更新会话上下文
- 记录交互历史 `record_interaction()`

### 1.6 SSE 流式输出

**文件**: `app/services/chat_runtime/stream_adapter.py`

系统使用 Server-Sent Events (SSE) 进行流式输出，前端实时接收处理状态和数据。

#### SSE 事件类型

| 事件类型 | 说明 |
|---------|------|
| `plan` | 执行计划已生成 |
| `step` | 工具执行步骤 |
| `clarify` | 需要澄清 |
| `text` | 文本输出 |
| `answer` | 最终回复 |
| `error` | 错误信息 |
| `structured_data` | 结构化数据 |
| `end` | 对话结束 |

### 1.7 对话式表格选择

**文件**: `app/services/chat_runtime/orchestrator.py`

系统支持用户通过自然语言对话选择目标表格，而非强制用户手动选择。

#### 选择机制

当用户首次发起查询或未明确指定表格时，系统会：

1. **自动检索可用表格**: 从 `table_registry` 查询用户有权访问的表格列表
2. **生成表格选项**: 将表格列表转换为可选择的选项列表
3. **发送澄清事件**: 通过 SSE 返回 `clarify` 事件，前端渲染选择界面
4. **解析用户选择**: 根据用户的选择更新 `pending_clarify` 状态

#### 模糊匹配

系统支持用户使用表格别名或模糊名称进行选择：

- 用户输入 "销售表" → 系统匹配 "sales_data" 或 "销售数据表"
- 通过 `field_hints` 表存储用户定义的表格别名
- LLM 用于处理语义相似性匹配

#### 前端交互

**组件**: `ClarifyBubble`

前端接收到 `clarify` 事件后，显示表格选择面板：

```
┌─────────────────────────────────────────┐
│  请选择要分析的表格：                      │
│                                         │
│  ○ 销售数据表 (sales_data)              │
│  ○ 用户信息表 (user_info)               │
│  ○ 订单明细表 (order_details)           │
│                                         │
│  [ 取消 ]                               │
└─────────────────────────────────────────┘
```

### 1.8 分布式引导流程

**文件**: `app/services/guided_analysis_builder.py`

系统采用分布式引导策略，将复杂分析任务分解为多个简单步骤，逐步引导用户完善需求。

#### 引导阶段划分

| 阶段 | 状态 | 用户操作 |
|------|------|----------|
| 第一步 | `table_select` | 选择目标表格 |
| 第二步 | `column_select` | 选择分析列 |
| 第三步 | `analysis_select` | 选择分析方式 |

#### 第一步：表格选择

**触发条件**：
- 用户首次发起查询
- 用户明确要求切换表格 ("换个表" / "分析另一张表")
- 当前会话超时或 `pending_clarify` 已过期

**可选表格来源**：

```python
# 从用户已上传的文件对应的表格
table_registry WHERE owner_org_id = current_user.org_id

# 从用户历史使用过的表格
conversation_messages GROUP BY selected_table
```

**交互示例**：

```
用户：帮我分析一下数据
系统：请选择要分析的表格：
      [销售报表] [客户表] [库存表]
```

#### 第二步：列选择

**触发条件**：
- 用户已选择表格
- 用户未明确指定要分析的列

**可选列来源**：

```python
# 从选定表格的所有列
field_metadata WHERE table_id = selected_table_id

# 排除用户历史已过滤掉的列
# 优先展示数值型和日期型列（适合分析）
```

**列分类展示**：

| 列类型 | 说明 | 示例 |
|--------|------|------|
| `dimension` | 维度列 | 地区、产品类别、销售员 |
| `measure` | 度量列 | 销售额、数量、利润率 |
| `time` | 时间列 | 日期、周、月 |
| `id` | ID列 | 订单ID、用户ID（默认排除） |

**交互示例**：

```
用户：选择 [销售报表]
系统：请选择要分析的列（可多选）：
      维度: [ ] 地区 [ ] 产品类别 [ ] 销售渠道
      度量: [ ] 销售额 [ ] 销售数量 [ ] 成本
      时间: [ ] 销售日期

      [确认] [取消]
```

#### 第三步：分析方式选择

**触发条件**：
- 用户已选择表格和列
- 需要根据选择自动推荐合适的分析方式

**分析方式类型**：

| 分析方式 | 适用场景 | 生成图表 |
|----------|----------|----------|
| `trend` | 时间序列分析 | 折线图 |
| `compare` | 对比分析 | 柱状图 |
| `distribution` | 分布分析 | 饼图/直方图 |
| `topn` | Top N 分析 | 水平柱状图 |
| `correlation` | 相关性分析 | 散点图 |
| `summary` | 汇总统计 | 数字卡片 |

**智能推荐规则**：

```python
# 规则1：选择了时间列 → 推荐 trend
if has_time_column:
    recommend("trend")

# 规则2：选择了多个度量列 → 推荐 compare
if len(measure_columns) > 1:
    recommend("compare")

# 规则3：选择了单一度量列 → 推荐 distribution 或 summary
if len(measure_columns) == 1:
    recommend("distribution")

# 规则4：用户询问占比/比例 → 推荐 distribution
if "占比" in user_query or "比例" in user_query:
    recommend("distribution")
```

**交互示例**：

```
用户：选择 [地区] [销售额] [销售日期]
系统：请选择分析方式：
      📈 [趋势分析]  - 展示随时间变化的趋势
      📊 [对比分析]  - 对比不同维度的数值
      🥧 [分布分析]  - 展示各部分占比
      🏆 [Top N]    - 展示排名靠前的项

      [确认] [取消]
```

#### 引导状态持久化

**表**: `conversation_pending_clarify`

引导流程的状态持久化到数据库，支持会话恢复：

```python
{
    "session_id": "abc123",
    "state": "column_select",           # 当前引导阶段
    "selected_table": "sales_data",      # 已选表格
    "selected_columns": ["region"],      # 已选列（部分）
    "selected_analysis": null,           # 未选择分析方式
    "available_columns": [...],          # 当前步骤的可选列
    "available_analysis": [...],         # 当前步骤的可选分析方式
    "updated_at": "2026-05-28 10:00:00"
}
```

#### 跳过与返回

**跳过规则**：

- 用户明确指定所有信息时可跳过引导 ("分析2024年销售趋势")
- 直接进入执行阶段

**返回规则**：

- 用户输入 "重新选择" → 重置 `pending_clarify` 回到第一步
- 用户输入 "换个列" → 返回第二步重新选择列
- 用户输入 "换个分析方式" → 返回第三步重新选择

#### 异常处理

| 异常场景 | 处理策略 |
|----------|----------|
| 用户取消选择 | 保留已选信息，等待用户下一步输入 |
| 超时未选择 | 重新发送 `clarify` 事件，附带超时提示 |
| 无可用表格 | 提示用户先上传 Excel 文件 |
| 无可用列 | 提示表格结构异常，提供表结构查看选项 |

---

## 二、记忆系统

### 2.1 系统概述

记忆系统分为短期记忆和长期记忆两个层次，确保对话的连贯性和个性化服务。

### 2.2 短期记忆 (Conversation Memory)

**文件**: `app/services/conversation_memory.py`

短期记忆负责管理当前对话会话的上下文信息。

#### 存储结构

- **主存储**: Redis (通过 `redis_client.py`)
- **降级存储**: 内存字典 `_history`

#### 核心数据结构

```python
{
    "conversation_id": str,
    "messages": [
        {"role": "user", "content": "...", "timestamp": "..."},
        {"role": "assistant", "content": "...", "timestamp": "..."}
    ],
    "pending_clarify": {
        "state": "table_select|column_select|analysis_select",
        "selected_table": "...",
        "selected_columns": [...],
        "selected_analysis": "..."
    },
    "last_intent": "direct_query"
}
```

#### 核心方法

| 方法 | 说明 |
|------|------|
| `add_interaction()` | 添加对话交互记录 |
| `get_history()` | 获取对话历史 |
| `set_pending_clarify()` | 设置待澄清状态 |
| `get_pending_clarify()` | 获取待澄清状态 |
| `clear_pending_clarify()` | 清除澄清状态 |
| `get_last_intent()` | 获取上一轮意图 |

### 2.3 长期记忆 (Memory Service)

**文件**: `app/services/memory_service.py`

长期记忆持久化存储用户偏好、业务规则和知识。

#### 数据库表结构

**表**: `memory_items`

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 主键 |
| scope | ENUM | 'user', 'org', 'table' |
| scope_id | INT | 对应用户/组织/表格ID |
| memory_type | VARCHAR | 'preference', 'alias_rule', 'business_rule' |
| content | JSON | 记忆内容 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |

#### 记忆类型

| 类型 | 说明 |
|------|------|
| `preference` | 用户偏好设置 |
| `alias_rule` | 字段别名映射规则 |
| `business_rule` | 业务规则定义 |

### 2.4 会话持久化

**数据库表**: `conversation_sessions` & `conversation_messages`

#### 会话表 (conversation_sessions)

| 字段 | 说明 |
|------|------|
| id | 会话ID |
| user_id | 用户ID |
| title | 会话标题 |
| created_at | 创建时间 |
| updated_at | 更新时间 |

#### 消息表 (conversation_messages)

| 字段 | 说明 |
|------|------|
| id | 消息ID |
| session_id | 会话ID |
| role | 'user' / 'assistant' |
| content | 消息内容 |
| sql_query | 关联的 SQL 查询 |
| intent_json | 意图识别结果 |
| chart_json | 图表配置 |
| created_at | 创建时间 |

### 2.5 待澄清状态持久化

**表**: `conversation_pending_clarify`

用于在多轮对话中保存用户的澄清选择状态。

| 字段 | 说明 |
|------|------|
| session_id | 会话ID |
| state | 当前澄清状态 |
| selected_table | 已选表格 |
| selected_columns | 已选列 |
| selected_analysis | 已选分析方式 |
| updated_at | 更新时间 |

---

## 三、文件系统

### 3.1 系统架构

文件系统负责 Excel 文件的上传、存储、处理和管理。

**核心服务**: `app/services/excel_service.py`

### 3.2 三数据源同步

系统维护三个数据源的同步：

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   MinIO     │ ←→  │   MySQL     │ ←→  │  Meta DB    │
│ (对象存储)   │     │ (数据表)     │     │ (元数据)    │
└─────────────┘     └─────────────┘     └─────────────┘
```

| 数据源 | 存储内容 |
|--------|----------|
| MinIO | Excel 文件原始内容 |
| MySQL | 解析后的表格数据 |
| Meta DB | 文件、表、字段元数据 |

### 3.3 上传流程

**API 端点**: `POST /api/excel/upload`

#### 上传方式

1. **普通上传**: 单文件直接上传
2. **流式上传**: 大文件流式处理
3. **分片上传**: 支持断点续传

**分片上传端点**: `POST /api/excel/upload/chunk/{chunk_id}`

#### 处理流程

```
1. 接收文件 → 2. 保存本地备份 → 3. 上传至 MinIO → 4. 队列任务
                                                              ↓
5. 更新文件注册表 ← 4. 解析 Excel → 3. 创建 MySQL 表 → 2. 推断列类型
```

### 3.4 文件服务 (ExcelService)

**文件**: `app/services/excel_service.py`

#### 核心方法

| 方法 | 说明 |
|------|------|
| `save_file()` | 保存文件到 MinIO 并创建本地备份 |
| `import_excel()` | 解析 Excel 并导入 MySQL |
| `create_table()` | 创建 MySQL 表 |
| `insert_data()` | 插入数据 |
| `infer_schema()` | 推断列类型 |
| `sync_all_data_sources()` | 同步三个数据源 |

### 3.5 异步任务队列

**文件**: `app/core/task_queue.py`

使用 Redis 实现异步任务队列。

#### 队列状态

| 状态 | 说明 |
|------|------|
| `pending` | 等待处理 |
| `processing` | 处理中 |
| `done` | 已完成 |
| `failed` | 失败 |

#### 任务处理

**Worker**: `app/core/worker.py`

- 从队列获取待处理任务
- 调用 `ExcelService.import_excel()` 处理
- 更新任务状态和结果
- 失败时记录错误信息

### 3.6 元数据管理

**Meta 数据库** (`meta`)

#### 文件注册表 (file_registry)

| 字段 | 说明 |
|------|------|
| id | 主键 |
| filename | 文件名 |
| minio_path | MinIO 存储路径 |
| parse_status | 解析状态 |
| row_count | 行数 |
| created_at | 上传时间 |

#### 表注册表 (table_registry)

| 字段 | 说明 |
|------|------|
| id | 主键 |
| physical_table_name | 物理表名 |
| display_name | 显示名称 |
| owner_org_id | 所属组织 |
| file_id | 关联文件 |

#### 字段元数据 (field_metadata)

| 字段 | 说明 |
|------|------|
| id | 主键 |
| table_id | 表ID |
| field_name | 字段名 |
| data_type | 数据类型 |
| description | 字段描述 |

### 3.7 AI 生成元数据

**文件**: `app/services/generated_metadata_draft_service.py`

系统使用 LLM 自动生成：

- **表描述**: AI 生成表格业务描述
- **字段提示**: 用户关键词到字段的映射

### 3.8 对象存储 (MinIO)

**文件**: `app/core/minio_client.py`

#### 核心方法

| 方法 | 说明 |
|------|------|
| `upload_file()` | 上传文件 |
| `download_file()` | 下载文件 |
| `list_files()` | 列出文件 |
| `delete_file()` | 删除文件 |

### 3.9 文件管理前端

**组件**: `chatExcel-Langchain-front/src/components/file-manager/FileManager.tsx`

#### 功能

- 文件列表展示
- 上传进度显示
- 任务状态监控
- 文件删除管理

---

## 四、API 接口

### 4.1 认证接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/auth/login` | 用户登录 |
| POST | `/api/auth/register` | 用户注册 |
| POST | `/api/auth/logout` | 用户登出 |
| GET | `/api/auth/me` | 获取当前用户 |
| GET | `/api/auth/check` | 检查认证状态 |

### 4.2 Excel 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/excel/upload` | 上传 Excel |
| POST | `/api/excel/upload/stream` | 流式上传 |
| POST | `/api/excel/upload/chunk/{id}` | 分片上传 |
| GET | `/api/excel/tables` | 获取表格列表 |
| GET | `/api/excel/table/{name}` | 获取表结构 |
| GET | `/api/excel/files` | 获取文件列表 |
| POST | `/api/excel/description/save` | 保存表描述 |
| POST | `/api/excel/sql/execute` | 执行 SQL |
| POST | `/api/excel/sync` | 同步数据源 |
| GET | `/api/excel/task/{id}` | 获取任务状态 |

### 4.3 对话接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/chat/query` | 发送查询 (SSE流式) |

### 4.4 管理接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/admin` | 管理后台首页 |
| POST | `/admin/replay` | 重放对话 |
| POST | `/admin/trace` | 追踪记录 |

---

## 五、数据库 schema

### 5.1 主数据库 (langchain)

存储用户上传的 Excel 数据表。

### 5.2 Meta 数据库 (meta)

存储系统元数据和用户会话信息。

```
┌──────────────────┐     ┌──────────────────┐
│  file_registry   │────→│  table_registry   │
└──────────────────┘     └────────┬─────────┘
                                  ↓
                         ┌──────────────────┐
                         │  field_metadata   │
                         └──────────────────┘

┌─────────────────────────┐     ┌─────────────────────────┐
│ conversation_sessions   │────→│ conversation_messages   │
└─────────────────────────┘     └─────────────────────────┘

┌─────────────────────────────┐
│  conversation_pending_clarify │
└─────────────────────────────┘

┌──────────────────┐
│   memory_items   │
└──────────────────┘
```

---

## 六、前端架构

### 6.1 技术栈

- React 19 + TypeScript 5
- Tailwind CSS 4
- ECharts 图表
- i18next 国际化

### 6.2 核心组件

| 组件 | 说明 |
|------|------|
| `DashboardShell` | 主布局框架 |
| `ConversationTimeline` | 对话时间线 |
| `UserBubble` | 用户消息气泡 |
| `AssistantBubble` | 助手消息气泡 |
| `ArtifactBubble` | 图表/数据展示气泡 |
| `ClarifyBubble` | 澄清选择气泡 |

### 6.3 SSE 事件处理

**文件**: `chatExcel-Langchain-front/src/features/chatTimeline/sseEventReducer.ts`

状态机处理 SSE 事件类型：`plan` → `step` → `clarify/text/answer` → `structured_data` → `end`

---

## 七、部署架构

### 7.1 Docker 部署

**目录**: `deploy/`

包含 MySQL、Redis、MinIO 的 Docker Compose 配置。

### 7.2 环境变量

**后端** (`.env`):
- 数据库连接配置
- Redis 连接配置
- MinIO 配置
- LLM API Key
- CORS 配置

**前端** (`.env`):
- API 服务地址

---

## 八、核心流程图

### 8.1 对话流程

```
用户输入自然语言问题
         ↓
    意图识别分类
         ↓
    生成执行计划
         ↓
   ┌────┴────┐
   ↓         ↓
 执行工具    发起澄清
   ↓         ↓
   └────┬────┘
        ↓
   SSE 流式输出结果
        ↓
   记忆系统更新
```

### 8.2 文件上传流程

```
选择文件 → 分片上传 → MinIO存储 → 队列任务
                                    ↓
                              解析Excel
                                    ↓
                           推断Schema → 创建MySQL表
                                    ↓
                              插入数据
                                    ↓
                         更新Meta元数据
                                    ↓
                         AI生成表描述和字段提示
```