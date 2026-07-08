# 📑 灵犀智助 · 项目文档目录

> **项目名称**：灵犀智助 · Lingxi Intelligent Assistant  
> **版本**：v2.0（多轮对话记忆增强）  
> **最后更新**：2026-06-26  
> **文档用途**：项目全局导航与章节索引，供开发者/评审者快速定位各模块内容。

---

## 目录

**一、项目设计要求** …………………………………………………（见第1章）

&emsp;1.1 项目背景与定位  
&emsp;1.2 功能需求清单  
&emsp;1.3 非功能性需求  
&emsp;1.4 设计原则：「先结构化，再回答」

**二、整体方案选择** …………………………………………………（见第2章）

&emsp;2.1 架构模式选型：前后端分离 vs 单体  
&emsp;2.2 技术栈选型  
&emsp;&emsp;2.2.1 后端框架：FastAPI  
&emsp;&emsp;2.2.2 前端框架：Streamlit  
&emsp;&emsp;2.2.3 AI 框架：LangChain  
&emsp;&emsp;2.2.4 大模型平台：DashScope（通义千问）  
&emsp;&emsp;2.2.5 向量数据库：ChromaDB  
&emsp;&emsp;2.2.6 对话存储：SQLite  
&emsp;2.3 模型选择策略  
&emsp;2.4 方案对比与取舍

**三、系统架构设计** …………………………………………………（见第3章）

&emsp;3.1 总体架构图  
&emsp;3.2 前后端分层设计  
&emsp;3.3 核心数据流  
&emsp;3.4 API 接口设计  
&emsp;&emsp;3.4.1 统一对话入口 `/chat`  
&emsp;&emsp;3.4.2 对话记忆管理端点  
&emsp;&emsp;3.4.3 原子能力端点  
&emsp;3.5 全链路 Trace 可观测性设计

**四、意图识别模块设计** ……………………………………………（见第4章）

&emsp;4.1 设计思路：「先结构化，再回答」  
&emsp;4.2 意图枚举定义  
&emsp;4.3 结构化 JSON 合同格式  
&emsp;4.4 Prompt 模板设计  
&emsp;4.5 路由分发机制  
&emsp;4.6 低置信度兜底策略  
&emsp;4.7 级联优化方案（规划中）  
&emsp;&emsp;（详见 `docs/intent-cascade-design.md`）

**五、RAG 检索增强模块设计** ……………………………………（见第5章）

&emsp;5.1 PDF 文档加载与切分策略  
&emsp;5.2 向量化与 Chroma 存储  
&emsp;5.3 相似度检索机制  
&emsp;5.4 带引用溯源的答案生成  
&emsp;5.5 多文档 Collection 隔离  
&emsp;5.6 一次性 RAG（`ask_with_pdf`）

**六、数据分析 Agent 模块设计** …………………………………（见第6章）

&emsp;6.1 DataFrame 元信息构造  
&emsp;6.2 自然语言 → Pandas 代码生成  
&emsp;6.3 代码执行与结果捕获  
&emsp;6.4 图表自动生成  
&emsp;6.5 安全性分析与沙箱化建议

**七、视觉信息提取模块设计** ……………………………………（见第7章）

&emsp;7.1 Vision 模型调用机制  
&emsp;7.2 结构化 JSON 输出契约  
&emsp;7.3 发票专项识别  
&emsp;7.4 JSON → 交付物生成链路  
&emsp;7.5 file:// 路径构造约定

**八、多轮对话记忆模块设计** ……………………………………（见第8章）

&emsp;8.1 重构背景与动机  
&emsp;8.2 数据模型设计  
&emsp;&emsp;8.2.1 Conversation 模型  
&emsp;&emsp;8.2.2 Message 模型  
&emsp;8.3 SQLite 数据库设计  
&emsp;8.4 Token 感知裁剪算法  
&emsp;8.5 LLM 对话摘要生成  
&emsp;8.6 上下文注入机制  
&emsp;8.7 自动摘要触发策略  
&emsp;&emsp;（详见 `docs/memory-refactor-v2.md`）

**九、前端界面设计** …………………………………………………（见第9章）

&emsp;9.1 Streamlit 页面布局  
&emsp;9.2 侧边栏对话管理  
&emsp;9.3 文件上传与智能路由  
&emsp;9.4 多端点协同调用

**十、配置管理与部署** ………………………………………………（见第10章）

&emsp;10.1 环境变量驱动配置  
&emsp;10.2 模型配置  
&emsp;10.3 RAG 参数配置  
&emsp;10.4 记忆模块配置  
&emsp;10.5 启动方式  
&emsp;10.6 一键启动脚本

**十一、调试与测试分析** …………………………………………（见第11章）

&emsp;11.1 全链路 Trace 追踪  
&emsp;&emsp;11.1.1 Trace 数据结构  
&emsp;&emsp;11.1.2 分阶段耗时记录  
&emsp;&emsp;11.1.3 错误自动分类  
&emsp;11.2 各能力性能指标  
&emsp;11.3 数据库调试工具  
&emsp;11.4 常见问题排查  
&emsp;11.5 调优建议

**十二、后续规划与演进方向** ……………………………………（见第12章）

&emsp;12.1 意图识别级联优化  
&emsp;12.2 Agent 沙箱化改造  
&emsp;12.3 流式输出（SSE）  
&emsp;12.4 语义记忆检索  
&emsp;12.5 Docker 容器化部署

**附录 A — 项目文件清单** ………………………………………（见附录）

**附录 B — 配置项速查表** ………………………………………（见附录）

**附录 C — API 端点速查表** ………………………………………（见附录）

**附录 D — 设计约定速查** ………………………………………（见附录）

---

# 第1章 · 项目设计要求

## 1.1 项目背景与定位

**灵犀智助**是一个企业级 AI 智能助手平台，采用前后端分离架构，通过意图识别路由将用户自然语言精准分发到对应能力链路，整合了 **RAG 检索增强问答**、**数据分析 Agent**、**视觉信息提取** 和 **多轮对话记忆** 四大核心能力。

- **定位**：企业级 AI Copilot 平台
- **开发框架**：LangChain
- **大模型**：阿里云 DashScope（通义千问系列）
- **设计哲学**：「先结构化，再回答」

## 1.2 功能需求清单

| 编号 | 功能 | 说明 | 实现状态 |
|------|------|------|---------|
| F1 | 智能意图识别 | 自然语言 → 结构化 JSON（intent/slots/confidence），支持多意图 | ✅ 已实现 |
| F2 | RAG 文档问答 | PDF 向量检索 + 带引用溯源的答案生成 | ✅ 已实现 |
| F3 | 数据分析 Agent | 自然语言 → Pandas 代码 → 执行结果 + 可视化图表 | ✅ 已实现 |
| F4 | 视觉信息提取 | 通义千问 VL 识别图片，输出结构化 JSON | ✅ 已实现 |
| F5 | 多轮对话记忆 | SQLite 持久化 + Token 感知裁剪 + LLM 自动摘要 | ✅ v2.0 新增 |
| F6 | 全链路 Trace | 每个请求生成 trace_id，记录各阶段耗时与错误分类 | ✅ 已实现 |
| F7 | 对话管理 CRUD | 创建/查看/列举/删除对话，侧边栏管理 | ✅ v2.0 新增 |

## 1.3 非功能性需求

| 维度 | 要求 | 实现方式 |
|------|------|---------|
| **可控性** | 明确知道模型要做什么，避免自由发挥 | 结构化 JSON 合同 + 意图路由 |
| **可观测性** | 每一步可追踪，出错能定位 | Trace 全链路追踪 |
| **可扩展性** | 新增能力只需添加 intent 分支 | 四意图枚举 + 路由分发 |
| **可兜底** | 低置信度不硬路由 | 澄清追问 + 转人工提示 |
| **安全性** | API Key 不硬编码，文件类型校验 | 环境变量 + `.env` gitignore |
| **性能** | 意图识别 < 1s，RAG < 3s | 轻量模型分层 + 参数调优 |

## 1.4 设计原则：「先结构化，再回答」

```
用户自然语言输入
      ↓
意图识别器 → 结构化 JSON 合同（intent/slots/confidence）
      ↓
路由器 → 按 intent 分发
      ↓
┌─────────┬─────────┬─────────┬─────────┐
│ RAG     │ Agent   │ Vision  │ General │
│ (第5章) │ (第6章) │ (第7章) │ (兜底)  │
└─────────┴─────────┴─────────┴─────────┘
```

- 不直接让 LLM 自由回答，而是先输出可执行的结构化合同
- 基于合同做路由、补槽、兜底
- 类似企业软件中的"审批流程"，每一步可审计

---

# 第2章 · 整体方案选择

## 2.1 架构模式选型：前后端分离 vs 单体

| 方案 | 优点 | 缺点 | 结论 |
|------|------|------|------|
| **单体 Streamlit**（早期版 `chatbot.py`） | 快速原型，一个文件搞定 | 不易扩展、无 API 复用、前后端耦合 | ❌ 已废弃 |
| **前后端分离**（当前架构） | 前端可独立演进、API 可供第三方调用、各层独立测试 | 增加部署复杂度 | ✅ 当前方案 |

> 早期单体版 `chatbot.py` / `main.py`（根目录）已标记为历史参考，**不再维护**。

## 2.2 技术栈选型

### 2.2.1 后端框架：FastAPI

- **选择理由**：高性能异步 Web 框架，原生支持 Pydantic 数据校验，自动生成 Swagger 文档
- **替代方案**：Flask（同步、无自动文档）、Django（过重）

### 2.2.2 前端框架：Streamlit

- **选择理由**：Python 原生 Web UI，无需写 HTML/CSS/JS，适合 AI 数据应用快速开发
- **替代方案**：Gradio（功能较少）、React/Vue（需前端团队）

### 2.2.3 AI 框架：LangChain

- **选择理由**：成熟的 LLM 应用开发框架，提供 ChatModel、VectorStore、PromptTemplate 等标准抽象
- **替代方案**：LlamaIndex（偏向检索）、原生 DashScope SDK（缺少编排能力）

### 2.2.4 大模型平台：DashScope（通义千问）

- **选择理由**：阿里云生态，模型种类齐全（qwen-max / qwen-turbo / qwen-vl-max / text-embedding-v2）、中文能力强
- **替代方案**：OpenAI（网络受限）、文心一言（LangChain 集成不如 DashScope 完善）

### 2.2.5 向量数据库：ChromaDB

- **选择理由**：嵌入式向量库，零外部依赖，持久化到磁盘，适合单机场景
- **替代方案**：Milvus（需独立部署）、Pinecone（SaaS 收费）

### 2.2.6 对话存储：SQLite

- **选择理由**：Python 内置 `sqlite3`，零外部依赖，单机场景够用
- **替代方案**：PostgreSQL（功能强但需独立部署）、Redis（内存成本高）

## 2.3 模型选择策略

| 用途 | 模型 | 选择理由 |
|------|------|---------|
| 意图识别 | `qwen-turbo` | 轻量、速度快（< 1s）、成本低 |
| 主对话/RAG/Agent | `qwen-max` | 推理能力最强，代码生成质量高 |
| 视觉识别 | `qwen-vl-max` | 多模态视觉专用 |
| 向量嵌入 | `text-embedding-v2` | DashScope 内置，与 LLM 同平台 |
| 对话摘要 | `qwen-turbo` | 摘要任务轻量即可，节省成本 |

## 2.4 方案对比与取舍

| 决策点 | 选择 | 理由 |
|--------|------|------|
| Agent 代码执行 | `exec` 直接执行 | 当前阶段快速验证，生产需换沙箱 |
| 记忆存储 | SQLite 单机 | 当前阶段零依赖，生产可换 Redis + PostgreSQL |
| 前端路由 | 前端自行判断文件类型 + 调专用端点 | 降低 `/chat` 端点的文件传输复杂度 |
| 摘要策略 | 前 60% 消息 LLM 压缩 | 保留最近完整对话 + 节省 token |

---

# 第3章 · 系统架构设计

## 3.1 总体架构图

```
┌─────────────────────────────────────────────────────────────┐
│  前端层：frontend/app.py (Streamlit)                          │
│  侧边栏对话管理 · 聊天交互 · 文件上传（CSV/PDF/图片）          │
│       ↓ HTTP                                                  │
│  API 层：backend/main.py (FastAPI)                            │
│  统一 /chat 入口 · 对话记忆管理端点 · 原子能力端点              │
│       ↓                                                       │
│  Service 层（backend/services/）：                             │
│  ┌──────────────┬──────────────┬──────────────┬────────────┐ │
│  │IntentService │ RagService   │AgentService  │VisionService│ │
│  │  意图识别     │  RAG 问答    │  数据分析    │  视觉提取   │ │
│  └──────────────┴──────────────┴──────────────┴────────────┘ │
│              + MemoryService（多轮对话记忆，v2.0）             │
│       ↓                                                       │
│  基础设施：DashScope(通义千问) · Chroma 向量库 · SQLite 对话库 │
│           · TraceManager 全链路追踪                            │
└─────────────────────────────────────────────────────────────┘
```

## 3.2 前后端分层设计

| 层 | 文件 | 职责 |
|----|------|------|
| **前端层** | `frontend/app.py` | Streamlit UI：对话管理、聊天渲染、文件上传、多端点调用 |
| **API 层** | `backend/main.py` | FastAPI 端点：`/chat` 统一入口 + 对话 CRUD + 原子能力 |
| **Service 层** | `backend/services/*.py` | 业务逻辑：意图识别、RAG、Agent、Vision、Memory |
| **数据层** | `backend/models.py` | Pydantic 数据模型：Conversation、Message、请求/响应 |
| **持久层** | `backend/memory_db.py` | SQLite DDL + 连接工厂 |
| **配置层** | `backend/config.py` | AppConfig 单例，全部环境变量驱动 |
| **可观测层** | `backend/trace.py` | 全链路 Trace：trace_id + 分阶段耗时 + 错误分类 |

## 3.3 核心数据流

以统一入口 `POST /chat` 为例（`backend/main.py:336`）：

```
用户提问
  │
  ▼
① 无 conversation_id → MemoryService.create_conversation() 新建
② MemoryService.add_message(role="user") 落库
③ IntentService.recognize() → IntentResult{intent[], slots, confidence}
④ MemoryService.build_context() → 拼出「摘要 + 最近 N 轮」的上下文文本
⑤ 按 intent 路由（可多意图并发）：
     • rag_qa        → RagService.ask()（注入上下文，支持追问）
     • data_agent    → 提示走 /agent/analyze（需上传 CSV）
     • vision_extract→ 提示走 /vision/extract（需上传图片）
     • general       → ChatTongyi 直接回答（带历史 messages）
⑥ 拼装 answer，MemoryService.add_message(role="assistant") 落库
⑦ _maybe_summarize()：消息数超阈值时自动用 LLM 压缩早期消息为摘要
⑧ 返回 ChatResponse（含 intent/confidence/answer/trace）
```

## 3.4 API 接口设计

### 3.4.1 统一对话入口 `/chat`

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/chat` | 统一对话入口（意图识别 + 路由 + 记忆），无 conversation_id 时自动创建 |

**请求体**：
```json
{
  "conversation_id": "abc123...",  // 可选，不传则自动创建
  "question": "员工手册里病假最多几天？",
  "tags": []
}
```

**响应体**：
```json
{
  "conversation_id": "abc123...",
  "intent": ["rag_qa"],
  "confidence": 0.88,
  "route_description": "[Router] → 走 RAG 检索链路",
  "answer": "📄 RAG 回答:\n根据文档第12页...",
  "citations": [{"source": "...", "page": 12, "content": "..."}],
  "trace": {"trace_id": "t-abc...", "events": [...], "total_ms": 1920}
}
```

### 3.4.2 对话记忆管理端点

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/conversation/create` | 创建新对话 |
| GET | `/conversation/{id}` | 获取完整对话（含全部消息） |
| GET | `/conversation/{id}/history` | 获取裁剪后的历史（给 LLM 用） |
| POST | `/conversation/{id}/summarize` | 手动生成/刷新摘要 |
| GET | `/conversations` | 列举所有对话（按更新时间倒序） |
| DELETE | `/conversation/{id}` | 删除对话（级联删消息） |

### 3.4.3 原子能力端点

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/health` | 健康检查 |
| POST | `/intent/recognize` | 意图识别 |
| POST | `/rag/ingest` | 导入 PDF 到向量库 |
| POST | `/rag/ask` | RAG 问答 |
| POST | `/rag/ask_with_pdf` | 一次性 RAG（上传 PDF + 提问） |
| POST | `/agent/analyze` | 数据分析（上传 CSV + 自然语言） |
| POST | `/vision/extract` | 图片信息提取（上传图片 + 问题） |

> 所有原子端点均支持可选 `conversation_id`，传入后自动写回对话历史。

## 3.5 全链路 Trace 可观测性设计

每个请求生成唯一 `trace_id`，记录完整的分阶段处理流程：

```json
{
  "trace_id": "t-abc123def4",
  "name": "rag_ask",
  "events": [
    {"stage": "retrieval", "ok": true, "ms": 120, "duration_ms": 120},
    {"stage": "generation", "ok": true, "ms": 1920, "duration_ms": 1800}
  ],
  "total_ms": 1920,
  "ok": true
}
```

**错误自动分类**：`config_error` / `input_error` / `timeout` / `rate_limit` / `system_error`

---

# 第4章 · 意图识别模块设计

**实现文件**：`backend/services/intent_service.py`

## 4.1 设计思路

让 LLM 先输出"可执行的 JSON 合同"，而不是直接自由回答：

```
用户自然语言 → 意图识别器 → 结构化 JSON 合同 → 路由器 → 分发到对应能力
```

**优点**：
1. **可控** — 明确知道模型要做什么
2. **可观测** — 每一步都有 trace
3. **可扩展** — 新增能力只需加一个 intent 分支
4. **可兜底** — 低置信度转人工或提示用户换问法

## 4.2 意图枚举定义

```python
IntentName = Literal[
    "rag_qa",         # 知识库问答（RAG）
    "data_agent",     # 数据分析 Agent
    "vision_extract", # 多模态提取（Vision）
    "general",        # 普通闲聊/兜底
]
```

## 4.3 结构化 JSON 合同格式

```json
{
  "intent": ["rag_qa"],
  "slots": {
    "query": "员工病假最多几天？",
    "file_path": "?",
    "image_path": "?"
  },
  "confidence": 0.88
}
```

## 4.4 Prompt 模板设计

- **强约束**：system 消息明确"只输出 JSON，不要解释"
- **Few-shot**：覆盖数据分析、Vision、RAG 三种典型场景
- **规则明确**：图片类关键词 → vision_extract，统计/画图 → data_agent，文档/PDF → rag_qa

## 4.5 路由分发机制

```python
def route(ir: IntentResult) -> str:
    # 低置信度兜底
    if ir.confidence < 0.65:
        return "我没太理解你的需求..."
    
    # 按 intent 分发
    for intent in ir.intent:
        if intent == "rag_qa":      → RAG 检索链路
        elif intent == "data_agent":  → Data Agent
        elif intent == "vision_extract": → Vision 提取
        else:                         → 普通问答
```

## 4.6 低置信度兜底策略

- 置信度 < 0.65 或 intent 为空 → 触发澄清追问
- 不硬路由到错误的能力链路上
- 告知用户可选的能力方向

## 4.7 级联优化方案（规划中）

> 详见设计文档：`docs/intent-cascade-design.md`

规划了**三层级联**架构：
- **Layer 0**：确定性快通道（闲聊/关键词规则/意图延续/Embedding 匹配）— 零 LLM 调用
- **Layer 1**：LLM 轻量识别（qwen-turbo + last_intent 上下文）
- **Layer 2**：完整上下文精识别 + 澄清兜底

预期收益：减少 50%+ LLM 意图识别调用，日常场景零 LLM 短路。

---

# 第5章 · RAG 检索增强模块设计

**实现文件**：`backend/services/rag_service.py`

## 5.1 PDF 文档加载与切分策略

```
PDF 文件 → PyMuPDFLoader 加载 → RecursiveCharacterTextSplitter 切分
```

- **chunk_size**: 800 字符
- **chunk_overlap**: 120 字符（防止信息断裂）
- **分隔符优先级**: `\n\n` → `\n` → `。` → `！` → `？` → `；` → ` `

## 5.2 向量化与 Chroma 存储

- **Embedding 模型**: `text-embedding-v2`（DashScope）
- **向量库**: ChromaDB（嵌入式，持久化到 `.chroma/` 目录）
- **Collection 隔离**: 按 `collection` 名称分目录存储

## 5.3 相似度检索机制

```python
retriever = store.as_retriever(search_kwargs={"k": 4})  # 默认检索 top-4
results = retriever.invoke(question)
```

## 5.4 带引用溯源的答案生成

- 检索结果拼接为上下文
- Prompt 注入文档内容 + 对话上下文 + 用户问题
- 要求 LLM 标注来源页码
- 返回 `answer` + `citations[]`（含 source、page、content  snippet）

## 5.5 多文档 Collection 隔离

```
.chroma/
├── hr_docs/        # 人事文档
├── tech_docs/      # 技术文档
└── default/        # 默认
```

## 5.6 一次性 RAG（`ask_with_pdf`）

适用于用户临时上传 PDF 提问，不持久化到向量库。流程：
PDF → 临时文件 → 加载 → 切分 → 内存 Chroma → 检索 → 生成 → 清理临时文件

---

# 第6章 · 数据分析 Agent 模块设计

**实现文件**：`backend/services/agent_service.py`

## 6.1 DataFrame 元信息构造

让 LLM 了解数据结构（而非直接看数据）：

```python
df_meta = {
    "shape": (1000, 5),
    "columns": ["price", "area", "bedrooms", ...],
    "dtypes": {"price": "int64", "area": "float64", ...},
    "sample": "   price  area  bedrooms\n0  5000   120         3\n..."
}
```

## 6.2 自然语言 → Pandas 代码生成

```
用户：「统计 furnishingstatus 各类别的数量并画条形图」
      ↓
LLM 生成：「df['furnishingstatus'].value_counts().plot(kind='bar')」
```

`_generate_code()` 方法注入了完整的 DataFrame 元信息 + 对话上下文。

## 6.3 代码执行与结果捕获

```python
def _execute_code(code, df):
    old_stdout = sys.stdout
    sys.stdout = io.StringIO()    # 重定向 stdout 捕获 print 输出
    exec(code, {"df": df, "pd": pd, "np": np})
    output = sys.stdout.getvalue()
    sys.stdout = old_stdout
    return output
```

## 6.4 图表自动生成

- 代码中如果用 `matplotlib`，自动注入 `plt` 到执行环境
- 图表保存为 `chart.png`
- 前端检测到文件存在即展示

## 6.5 安全性分析与沙箱化建议

> ⚠️ **安全警告**：当前使用 `exec` 执行 LLM 生成的代码，存在任意代码执行风险。

**建议方案**：
| 方案 | 安全性 | 复杂度 | 推荐度 |
|------|--------|--------|--------|
| Docker 沙箱 | ⭐⭐⭐⭐⭐ | 中 | ✅ 推荐 |
| RestrictedPython | ⭐⭐⭐⭐ | 低 | ✅ 轻量方案 |
| 子进程隔离 | ⭐⭐⭐ | 中 | 可选 |

---

# 第7章 · 视觉信息提取模块设计

**实现文件**：`backend/services/vision_service.py`

## 7.1 Vision 模型调用机制

```python
vision_llm = ChatTongyi(model="qwen-vl-max", temperature=0)

msg = HumanMessage(content=[
    {"text": "请识别这张图片中的信息..."},
    {"image": "file:///path/to/image.png"},
])
resp = vision_llm.invoke([msg])
```

## 7.2 结构化 JSON 输出契约

```json
{
  "summary": "图片内容概述",
  "entities": ["识别出的实体列表"],
  "answer": "针对用户问题的答案"
}
```

## 7.3 发票专项识别

`extract_invoice()` 方法专门提取发票关键字段：
- 发票抬头（title）
- 金额（amount）
- 税号（tax_id）
- 日期（date）
- 商品/服务列表（items）

## 7.4 JSON → 交付物生成链路

```
图片 → Vision 模型识图 → 结构化 JSON (contract)
     → Writer 模型 → 交付物 (文案/报告)
```

两阶段分离的优势：出错时能精确定位是"没看懂图"还是"JSON 解析失败"。

## 7.5 file:// 路径构造约定

通义千问 Vision 要求的硬性约定：
```python
if not image_path.startswith("file://"):
    image_path = f"file://{os.path.abspath(image_path)}"
```

---

# 第8章 · 多轮对话记忆模块设计

**实现文件**：`backend/services/memory_service.py`、`backend/memory_db.py`、`backend/models.py`

> 完整设计文档：`docs/memory-refactor-v2.md`

## 8.1 重构背景与动机

v2.0 之前的根本问题：**刷新即丢失、无上下文**。

| 维度 | v1.0 | v2.0 |
|------|------|------|
| 存储 | `st.session_state` 纯内存 | SQLite 持久化 |
| 覆盖范围 | 仅 `general_answer` 用历史 | RAG/Agent/Vision 全覆盖 |
| 上下文窗口 | 硬编码 10 轮 | Token 感知动态裁剪 |
| 数据模型 | ad-hoc dict | Pydantic BaseModel |
| 记忆策略 | 无 | 摘要 + 裁剪两段式 |

## 8.2 数据模型设计

### 8.2.1 Conversation 模型

```python
class Conversation(BaseModel):
    id: str              # UUID 字符串
    title: str           # 对话标题
    messages: List[Message]
    summary: str         # LLM 生成的对话摘要
    created_at: str
    updated_at: str
```

### 8.2.2 Message 模型

```python
class Message(BaseModel):
    id: Optional[int]
    role: Literal["user", "assistant", "system"]
    content: str
    intent: str          # 消息对应的意图类型
    metadata: Dict[str, Any]
    created_at: str
```

## 8.3 SQLite 数据库设计

```sql
CREATE TABLE conversations (
    id TEXT PRIMARY KEY, title TEXT, summary TEXT,
    created_at TEXT, updated_at TEXT
);

CREATE TABLE messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id TEXT NOT NULL,
    role TEXT NOT NULL, content TEXT NOT NULL,
    intent TEXT, metadata TEXT, created_at TEXT,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
);
```

## 8.4 Token 感知裁剪算法

```
早期消息 ──LLM 压缩──→ 摘要（≤200字，注入 prompt 前置）
近期消息 ────────────→ 完整保留（Token 感知裁剪）
全量历史 ────────────→ SQLite 持久化（永不丢失）
```

核心算法 `_trim_by_tokens()`：从最新往最早遍历，累计 token 不超预算。

Token 计数策略：优先 `tiktoken` 精确计数，不可用时降级为 `字符数 // 2`。

## 8.5 LLM 对话摘要生成

- **摘要范围**：前 60% 消息
- **摘要模型**：`qwen-turbo`（轻量，省成本）
- **摘要长度**：≤ 200 字（可配置 `MEMORY_SUMMARY_MAX_CHARS`）
- **降级策略**：LLM 调用失败时，降级为简单统计：`"用户与助手进行了N轮对话。"`

## 8.6 上下文注入机制

`build_context()` 方法格式化输出，供各能力 prompt 注入：

```
[对话历史摘要]
用户此前询问了员工手册中的请假规定...

[最近对话]
用户: 病假最多几天？
助手: 根据手册第12页，每年可休15天带薪病假。
```

## 8.7 自动摘要触发策略

```python
def needs_summary(conversation_id):
    1. 摘要功能已启用 (MEMORY_SUMMARY_ENABLED=true)
    2. 消息数 > MEMORY_MAX_TURNS (默认 20)
    3. 尚未生成摘要，或消息数量翻倍后需要刷新
```

---

# 第9章 · 前端界面设计

**实现文件**：`frontend/app.py`

## 9.1 Streamlit 页面布局

```
┌──────────────────────────────────────────┐
│ 标题: 🤖 Enterprise AI Copilot          │
│ 副标题: 当前对话状态                      │
├────────────────┬─────────────────────────┤
│ 侧边栏         │ 对话区域                 │
│ ├ 配置(Api URL)│ ├ 历史消息渲染           │
│ ├ 对话列表      │ │  - 用户消息            │
│ │  - 新建/删除  │ │  - 助手回复(含意图徽章) │
│ │  - 切换对话   │ ├ 聊天输入框             │
│ ├ 文件上传      │                         │
│ │  - CSV        │                         │
│ │  - PDF        │                         │
│ │  - 图片       │                         │
└────────────────┴─────────────────────────┘
```

## 9.2 侧边栏对话管理

- **新建对话**：`POST /conversation/create`
- **切换对话**：`GET /conversation/{id}` 加载消息
- **删除对话**：`DELETE /conversation/{id}`
- **刷新列表**：`GET /conversations`
- **当前对话高亮**：🔵 蓝色标记

## 9.3 文件上传与智能路由

前端自行判断文件类型 + 调用对应专用端点：

| 条件 | 调用端点 |
|------|---------|
| CSV 已上传 + intent=data_agent | `POST /agent/analyze` |
| PDF 已上传 + intent=rag_qa | `POST /rag/ask_with_pdf` |
| 图片已上传 + intent=vision_extract | `POST /vision/extract` |
| 其他 | `POST /chat`（统一入口） |

## 9.4 多端点协同调用

```python
def handle_user_input(prompt):
    # 1. 意图识别
    intent_result = _recognize_intent(prompt)
    
    # 2. 智能路由
    if "data_agent" in intents and csv_uploaded:
        answer = _call_agent(prompt, conv_id)     # /agent/analyze
    elif "rag_qa" in intents and pdf_uploaded:
        answer = _call_rag(prompt, conv_id)        # /rag/ask_with_pdf
    elif "vision_extract" in intents and img_uploaded:
        answer = _call_vision(prompt, conv_id)     # /vision/extract
    else:
        answer = send_chat(prompt, conv_id)        # /chat (统一入口)
```

---

# 第10章 · 配置管理与部署

**实现文件**：`backend/config.py`

## 10.1 环境变量驱动配置

所有配置通过环境变量覆盖，使用 dataclass 单例模式：

```python
@dataclass
class AppConfig:
    dashscope_api_key: str      # DASHSCOPE_API_KEY
    llm_model: str              # LLM_MODEL
    intent_model: str           # INTENT_MODEL
    vision_model: str           # VISION_MODEL
    embedding_model: str        # EMBEDDING_MODEL
    # ... 20+ 配置项
```

## 10.2 模型配置

| 环境变量 | 默认值 | 用途 |
|---------|--------|------|
| `DASHSCOPE_API_KEY` | `""` | **必填**，通义千问密钥 |
| `LLM_MODEL` | `qwen-max` | 主对话/RAG/Agent 模型 |
| `INTENT_MODEL` | `qwen-turbo` | 意图识别（轻量省成本） |
| `VISION_MODEL` | `qwen-vl-max` | 视觉模型 |
| `EMBEDDING_MODEL` | `text-embedding-v2` | 向量嵌入 |

## 10.3 RAG 参数配置

| 环境变量 | 默认值 | 用途 |
|---------|--------|------|
| `CHROMA_PERSIST_DIR` | `.chroma` | 向量库根目录 |
| `CHUNK_SIZE` | `800` | 分块大小 |
| `CHUNK_OVERLAP` | `120` | 分块重叠 |
| `RETRIEVAL_K` | `4` | 检索条数 |

## 10.4 记忆模块配置

| 环境变量 | 默认值 | 用途 |
|---------|--------|------|
| `MEMORY_DB_PATH` | `.memory/conversations.db` | SQLite 路径 |
| `MEMORY_MAX_TOKENS` | `4000` | 历史 token 上限 |
| `MEMORY_MAX_TURNS` | `20` | 保留轮次上限 |
| `MEMORY_SUMMARY_ENABLED` | `true` | 启用自动摘要 |
| `MEMORY_SUMMARY_MODEL` | `qwen-turbo` | 摘要模型 |
| `MEMORY_SUMMARY_MAX_CHARS` | `200` | 摘要最大字符数 |

## 10.5 启动方式

**后端**（终端 1）：
```bash
cd backend
uvicorn main:app --port 8000 --reload
```

**前端**（终端 2）：
```bash
cd frontend
streamlit run app.py
```

- 前端界面：http://localhost:8501
- API 文档（Swagger）：http://localhost:8000/docs

## 10.6 一键启动脚本

```bash
# 先配置 DASHSCOPE_API_KEY（环境变量或 backend/.env）
pip install -r requirements.txt

# 终端 1
uvicorn backend.main:app --port 8000 --reload &

# 终端 2
streamlit run frontend/app.py
```

---

# 第11章 · 调试与测试分析

## 11.1 全链路 Trace 追踪

**实现文件**：`backend/trace.py`

### 11.1.1 Trace 数据结构

```python
@dataclass
class TraceEvent:
    stage: str           # 阶段名称（retrieval/generation/tool_call）
    ok: bool             # 是否成功
    ms: int              # 累计耗时（毫秒）
    duration_ms: int     # 阶段耗时（毫秒）
    meta: dict           # 关键元数据（k 值、文档数等）
```

### 11.1.2 分阶段耗时记录

```python
trace = Trace("rag_ask")
trace.mark("retrieval", True, {"k": 4, "docs_found": 4})
trace.mark("generation", True, {"answer_chars": 256})
# 返回体中带 trace 字段
return {"answer": answer, "trace": trace.dump()}
```

### 11.1.3 错误自动分类

```python
def classify_error(e: Exception) -> str:
    # config_error: API Key 缺失、认证失败
    # input_error: 格式错误、JSON 解析失败
    # timeout: 超时
    # rate_limit: 限流（429）
    # system_error: 其他
```

## 11.2 各能力性能指标

| 能力 | 参考耗时 | 主要瓶颈 |
|------|---------|---------|
| 意图识别 | < 1 秒 | qwen-turbo 推理 |
| RAG 检索 + 生成 | < 3 秒 | 向量检索 + qwen-max 生成 |
| 数据分析 | < 10 秒 | 代码生成 + exec 执行 |
| 视觉提取 | < 5 秒 | qwen-vl-max 推理 |
| 记忆裁剪 | 毫秒级 | SQLite 查询 + 内存计算 |

## 11.3 数据库调试工具

`check_db.py`：打印 SQLite 对话库内容，用于调试。

## 11.4 常见问题排查

| 问题 | 排查方向 |
|------|---------|
| 意图识别错误 | 检查 `trace.events` 中 intent 与 confidence |
| RAG 答案不相关 | 检查检索结果 `citations`、调大 `RETRIEVAL_K`、检查分块参数 |
| Agent 代码执行失败 | 检查 `trace.events` 中 execute_code 的错误信息 |
| Vision 无结果 | 检查图片路径、文件格式、API Key |
| 对话丢失 | 检查 `.memory/conversations.db` 是否存在 |

## 11.5 调优建议

1. **RAG 调优**：调节 `CHUNK_SIZE`（更大 = 更多上下文，更小 = 更精确检索）
2. **意图调优**：调整 `CONFIDENCE_THRESHOLD`（更高 = 更保守，更低 = 更激进）
3. **记忆调优**：调整 `MEMORY_MAX_TOKENS`（更大 = 更多上下文，但 token 成本更高）
4. **模型调优**：`general` 场景用 `qwen-turbo` 替代 `qwen-max` 可节省成本

---

# 第12章 · 后续规划与演进方向

## 12.1 意图识别级联优化

> 设计文档：`docs/intent-cascade-design.md`

- [ ] Layer 0 闲聊快通道（零 LLM）
- [ ] Layer 0 关键词规则引擎
- [ ] Layer 0 意图延续检测
- [ ] Layer 0 Embedding 相似度匹配
- [ ] Layer 1/2 LLM 识别 + 澄清兜底

## 12.2 Agent 沙箱化改造

- [ ] Docker 沙箱执行
- [ ] 或 RestrictedPython 轻量限制

## 12.3 流式输出（SSE）

- [ ] `/chat` 端点支持 Server-Sent Events
- [ ] 前端增量渲染回答文本

## 12.4 语义记忆检索

> 设计文档：`docs/memory-refactor-v2.md` 第 6 节

- [ ] 跨会话向量化长期记忆（ChromaDB）
- [ ] 重要性评分（LLM 自动筛选）
- [ ] 分层记忆：Working → Episodic → Semantic

## 12.5 Docker 容器化部署

- [ ] `Dockerfile` 前后端
- [ ] `docker-compose.yml` 一键编排
- [ ] 环境变量统一管理

---

# 附录 A — 项目文件清单

```
lingxi-intelligent-assistant/
├── backend/                          # ✅ 后端（FastAPI + Services）
│   ├── main.py                       # API 启动入口 + 全部端点 + 延迟初始化
│   ├── config.py                     # AppConfig 配置类（单例，全部环境变量驱动）
│   ├── models.py                     # Pydantic 数据模型（Conversation/Message/请求响应）
│   ├── memory_db.py                  # SQLite DDL 与连接工厂
│   ├── trace.py                      # 全链路 Trace（trace_id + 分阶段耗时 + 错误分类）
│   ├── requirements.txt              # 后端依赖
│   └── services/                     # 业务逻辑层（每个能力一个 Service）
│       ├── __init__.py               # 统一导出 5 个 Service
│       ├── intent_service.py         # 意图识别
│       ├── rag_service.py            # RAG 检索增强
│       ├── agent_service.py          # 数据分析 Agent
│       ├── vision_service.py         # 视觉信息提取
│       └── memory_service.py         # 多轮对话记忆
│
├── frontend/
│   ├── app.py                        # ✅ Streamlit 前端（对话管理 + 聊天 + 文件上传）
│   └── requirements.txt
│
├── docs/                             # 设计文档
│   ├── PROJECT_INDEX.md              # 👈 本文档（项目索引）
│   ├── intent-cascade-design.md      # 意图识别级联方案设计
│   └── memory-refactor-v2.md         # v2.0 记忆重构完整文档
│
├── .memory/                          # 运行时：SQLite 对话库（gitignore）
│   └── conversations.db
├── .chroma/                          # 运行时：Chroma 向量库（gitignore）
│
├── chatbot.py / chatbot_copy.py      # ⚠️ 早期单体版（历史参考，勿改）
├── main.py                           # ⚠️ 教学版 Capstone（历史参考）
├── check_db.py                       # 🔧 数据库调试脚本
├── requirements.txt                  # 根级依赖
├── pyproject.toml                    # Python 项目元信息
├── .gitignore
└── README.md
```

---

# 附录 B — 配置项速查表

| 环境变量 | 默认值 | 用途 |
|---------|--------|------|
| `DASHSCOPE_API_KEY` | `""` | **必填**，通义千问密钥 |
| `LLM_MODEL` | `qwen-max` | 主对话/RAG/Agent 模型 |
| `INTENT_MODEL` | `qwen-turbo` | 意图识别模型 |
| `VISION_MODEL` | `qwen-vl-max` | 视觉模型 |
| `EMBEDDING_MODEL` | `text-embedding-v2` | 向量嵌入模型 |
| `CHROMA_PERSIST_DIR` | `.chroma` | 向量库根目录 |
| `CHUNK_SIZE` | `800` | RAG 分块大小 |
| `CHUNK_OVERLAP` | `120` | RAG 分块重叠 |
| `RETRIEVAL_K` | `4` | RAG 检索条数 |
| `MEMORY_DB_PATH` | `.memory/conversations.db` | SQLite 路径 |
| `MEMORY_MAX_TOKENS` | `4000` | 历史 token 上限 |
| `MEMORY_MAX_TURNS` | `20` | 保留轮次上限 |
| `MEMORY_SUMMARY_ENABLED` | `true` | 启用自动摘要 |
| `MEMORY_SUMMARY_MODEL` | `qwen-turbo` | 摘要模型 |
| `MEMORY_SUMMARY_MAX_CHARS` | `200` | 摘要最大字符数 |
| `CONFIDENCE_THRESHOLD` | `0.65` | 意图低置信度阈值 |
| `API_HOST` / `API_PORT` | `0.0.0.0` / `8000` | 后端监听地址 |
| `ENV` | `development` | 环境标识 |

---

# 附录 C — API 端点速查表

## 对话记忆管理

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/conversation/create` | 创建新对话 |
| GET | `/conversation/{id}` | 获取完整对话 |
| GET | `/conversation/{id}/history` | 获取裁剪后的历史 |
| POST | `/conversation/{id}/summarize` | 手动生成摘要 |
| GET | `/conversations` | 列举所有对话 |
| DELETE | `/conversation/{id}` | 删除对话 |
| POST | `/chat` | **统一对话入口** |

## 原子能力

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/health` | 健康检查 |
| POST | `/intent/recognize` | 意图识别 |
| POST | `/rag/ingest` | 导入 PDF |
| POST | `/rag/ask` | RAG 问答 |
| POST | `/rag/ask_with_pdf` | 一次性 RAG |
| POST | `/agent/analyze` | 数据分析 |
| POST | `/vision/extract` | 图片提取 |

---

# 附录 D — 设计约定速查

1. **「先结构化，再回答」** — 意图识别输出 JSON 合同，不做自由文本路由
2. **每 Service 持有自己的 LLM 实例** — API 层用延迟初始化的单例管理
3. **Trace 必埋** — 每个阶段打点，返回体都带 `trace` 字段
4. **记忆两段式** — 早期消息摘要 + 近期完整保留
5. **Token 感知裁剪** — 优先 tiktoken，降级字符估算
6. **Agent exec 执行** — ⚠️ 生产需换沙箱
7. **Vision 需 file:// 路径** — 通义千问硬性要求
8. **SQLite 外键级联** — 删 conversation 自动删 messages

---

> **文档维护原则**：架构或文件职责发生变化时，请同步更新本文档。
> **最后更新**：2026-06-26 · **当前版本**：v2.0
