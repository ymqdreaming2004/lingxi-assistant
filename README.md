# 🤖 灵犀智助 · Lingxi Intelligent Assistant

> **企业级 AI 智能助手平台 | Enterprise AI Copilot Platform**

![Python](https://img.shields.io/badge/Python-3.12+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-red.svg)
![LangChain](https://img.shields.io/badge/LangChain-0.1+-orange.svg)
![Version](https://img.shields.io/badge/version-2.0-memory增强-blue)

---

## 📖 项目简介

**灵犀智助**是一个企业级 AI 智能助手平台，采用**前后端分离架构**，通过**意图识别路由**将用户自然语言精准分发到对应能力链路，整合了 **RAG 检索增强问答**、**数据分析 Agent**、**视觉信息提取** 和 **多轮对话记忆** 四大核心能力。

项目基于 LangChain 框架开发，遵循「**先结构化，再回答**」的设计哲学——让模型先输出可执行的结构化合同（意图/槽位/置信度），再据此路由，实现**可控、可观测、可扩展、可兜底**的企业级 AI 应用。

### ✨ 核心特性

- 🎯 **智能意图识别** — 自然语言 → 结构化 JSON（intent/slots/confidence），支持多意图
- 📚 **RAG 文档问答** — PDF 向量检索 + 带引用溯源的答案生成
- 📊 **数据分析 Agent** — 自然语言 → Pandas 代码 → 执行结果 + 可视化图表
- 🖼️ **视觉信息提取** — 通义千问 VL 识别图片，输出结构化 JSON
- 🧠 **多轮对话记忆** — SQLite 持久化 + Token 感知裁剪 + LLM 自动摘要（v2.0）
- 🔍 **全链路 Trace** — 每个请求生成 trace_id，记录各阶段耗时与错误分类

---

## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────────────┐
│  前端层：frontend/app.py (Streamlit)                              │
│  侧边栏对话管理 · 聊天交互 · 文件上传（CSV/PDF/图片）              │
│       ↓ HTTP                                                      │
│  API 层：backend/main.py (FastAPI)                                │
│  统一 /chat 入口 · 对话记忆管理端点 · 原子能力端点                  │
│       ↓                                                           │
│  Service 层（backend/services/）：                                │
│  ┌──────────────┬──────────────┬──────────────┬──────────────┐  │
│  │IntentService │ RagService   │AgentService  │VisionService │  │
│  │  意图识别     │  RAG 问答    │  数据分析    │  视觉提取    │  │
│  └──────────────┴──────────────┴──────────────┴──────────────┘  │
│              + MemoryService（多轮对话记忆，v2.0）                 │
│       ↓                                                           │
│  基础设施：DashScope(通义千问) · Chroma 向量库 · SQLite 对话库     │
│           · TraceManager 全链路追踪                                │
└─────────────────────────────────────────────────────────────────┘
```

### 架构设计思想：为什么「先结构化，再回答」？

1. **可控** — 明确知道模型要做什么（intent），避免自由发挥
2. **可观测** — 每一步都有 trace，出错能快速定位
3. **可扩展** — 新增能力只需添加一个 intent 分支
4. **可兜底** — 低置信度可转人工或提示用户换问法

---

## 📁 项目结构

```
lingxi-intelligent-assistant/
├── backend/                          # 后端服务（FastAPI + Services）
│   ├── main.py                       # API 启动入口 + 所有端点 + 服务延迟初始化
│   ├── config.py                     # AppConfig 配置类（单例，全部环境变量驱动）
│   ├── models.py                     # Pydantic 数据模型（Conversation/Message/请求响应）
│   ├── memory_db.py                  # SQLite DDL 与连接工厂（conversations + messages）
│   ├── trace.py                      # 全链路 Trace（trace_id + 分阶段耗时 + 错误分类）
│   ├── requirements.txt              # 后端依赖
│   └── services/                     # 业务逻辑层（每个能力一个 Service）
│       ├── __init__.py               # 统一导出 5 个 Service
│       ├── intent_service.py         # 意图识别：LLM 输出结构化 JSON 合同
│       ├── rag_service.py            # RAG：PDF→切分→Chroma→检索→带引用生成
│       ├── agent_service.py          # 数据分析：自然语言→Pandas 代码→exec 执行
│       ├── vision_service.py         # 视觉：图片→结构化 JSON→答案
│       └── memory_service.py         # 多轮对话记忆：CRUD + Token 裁剪 + LLM 摘要
│
├── frontend/
│   ├── app.py                        # Streamlit 前端（对话管理 + 聊天 + 文件上传）
│   └── requirements.txt
│
├── docs/                             # 设计文档
│   ├── PROJECT_INDEX.md              # 项目索引（新人上手导航）
│   ├── intent-cascade-design.md      # 意图识别级联方案设计
│   └── memory-refactor-v2.md         # v2.0 记忆重构完整文档
│
├── archive/                          # ⚠️ 历史参考代码（勿改）
│   ├── main.py                       #   教学版 Capstone（历史参考）
│   ├── chatbot.py                    #   早期单体版（历史参考）
│   └── chatbot_copy.py               #   早期副本（历史参考）
│
├── scripts/                          # 🔧 工具脚本
│   ├── check_db.py                   #   SQLite 调试工具
│   ├── test01.py                     #   临时测试
│   ├── render_cover.py               #   HTML→PDF 封面渲染
│   ├── generate_report.py            #   PDF 报告生成（ReportLab）
│   └── generate_docx.js              #   DOCX 报告生成（Node.js）
│
├── reports/                          # 📊 报告生成产物
│   ├── assets/
│   │   └── cover.html                #   封面 HTML 模板
│   ├── cover.pdf / body.pdf          #   PDF 报告文件
│   ├── Lingxi_Project_Report*.pdf    #   项目报告
│   ├── 灵犀智助_设计报告.docx         #   设计报告
│   └── chart_*.png / price_vs_area.png  # 数据分析图表
│
├── .memory/                          # 运行时：SQLite 对话库（gitignore）
│   └── conversations.db
├── .chroma/                          # 运行时：Chroma 向量库（gitignore）
│
├── requirements.txt                  # 根级依赖（后端依赖并集）
├── pyproject.toml                    # Python 项目元信息
├── package.json / package-lock.json  # Node.js 依赖（docx 生成）
├── uv.lock                           # uv 锁文件
├── .gitignore
└── README.md
```

---

## 🛠️ 技术栈

### 后端

| 类别 | 技术 | 说明 |
|------|------|------|
| **Web 框架** | FastAPI + Uvicorn | 高性能异步 Web API |
| **AI 框架** | LangChain + langchain-community | 大语言应用开发 |
| **LLM SDK** | DashScope（通义千问） | qwen-max / qwen-turbo / qwen-vl-max |
| **向量数据库** | ChromaDB | 嵌入式向量库，RAG 文档检索 |
| **对话存储** | SQLite（内置 sqlite3） | 零外部依赖，对话持久化 |
| **数据处理** | Pandas / NumPy / Matplotlib | 数据分析 Agent |
| **文档解析** | PyMuPDF | PDF 加载与切分 |
| **数据校验** | Pydantic v2 | 类型安全的请求/响应模型 |
| **Token 计数** | tiktoken | 多轮对话 token 感知裁剪 |

### 前端

| 类别 | 技术 | 说明 |
|------|------|------|
| **Web UI** | Streamlit | Python Web 应用框架 |
| **HTTP 客户端** | Requests | 调用后端 RESTful API |
| **数据展示** | Pandas | 分析结果展示 |

### 运行环境

- **Python**: >= 3.12
- **操作系统**: Windows / Linux / macOS
- **API 密钥**: DashScope API Key（通义千问）

---

## 🚀 快速开始

### 1. 安装依赖

```bash
# 后端依赖
pip install -r backend/requirements.txt

# 前端依赖
pip install -r frontend/requirements.txt
```

### 2. 配置环境变量

创建 `backend/.env` 文件（或在环境中配置）：

```bash
# 必填
DASHSCOPE_API_KEY=your_dashscope_api_key_here

# 模型配置（可选，有默认值）
LLM_MODEL=qwen-max          # 主对话/RAG/Agent 模型
INTENT_MODEL=qwen-turbo     # 意图识别（轻量省成本）
VISION_MODEL=qwen-vl-max    # 视觉模型
EMBEDDING_MODEL=text-embedding-v2
```

> 完整配置项见下方 [配置项说明](#️-配置项说明) 章节。

### 3. 启动服务

**终端 1 — 启动后端 API：**

```bash
cd backend
uvicorn main:app --port 8000 --reload
```

**终端 2 — 启动前端 UI：**

```bash
cd frontend
streamlit run app.py
```

### 4. 访问应用

- **前端界面**: http://localhost:8501
- **API 文档（Swagger）**: http://localhost:8000/docs
- **ReDoc 文档**: http://localhost:8000/redoc

---

## 🎯 核心能力

### 1. 智能意图识别路由

将用户自然语言输入解析为结构化 JSON 合同，支持多意图：

```json
{
  "intent": ["rag_qa"],
  "slots": {
    "query": "病假最多几天",
    "file_path": "?",
    "image_path": "?"
  },
  "confidence": 0.88
}
```

**意图枚举（4 种）**：`rag_qa`（知识库问答）/ `data_agent`（数据分析）/ `vision_extract`（视觉提取）/ `general`（普通问答）

### 2. RAG 检索增强问答

```
上传 PDF → PyMuPDF 加载 → RecursiveCharacterTextSplitter 切分
       → DashScope Embedding 向量化 → Chroma 存储
       → 相似度检索 top-k → 结合对话上下文 → LLM 生成带引用答案
```

**特点**：支持多文档 collection 隔离、引用来源带页码可追溯、可配置检索参数（k 值、分块大小）。

### 3. 数据分析 Agent

```
上传 CSV → 构造 DataFrame 元信息（shape/columns/dtypes/sample）
       → LLM 生成 Pandas 代码 → exec 执行 → 捕获 stdout + 图表
```

**示例**：
- 用户：「统计 furnishingstatus 各类别的数量并画条形图」
- 生成：`df['furnishingstatus'].value_counts().plot(kind='bar')`

> ⚠️ 安全提示：Agent 用 `exec` 执行 LLM 生成代码，生产环境建议替换为沙箱（Docker/RestrictedPython）。

### 4. 视觉信息提取

```
上传图片 → 转 file:// 路径 → qwen-vl-max 识别 → 结构化 JSON contract
       → 针对问题生成答案
```

**应用场景**：发票 OCR、表格提取、证件识别、截图分析。

### 5. 多轮对话记忆（v2.0 核心）

这是 v2.0 相对 v1.0 的**关键升级**，解决了早期版本「刷新即丢、无上下文」的顽疾：

```
早期消息 ──LLM 压缩──→ 摘要（≤200字，注入 prompt 前置）
近期消息 ────────────→ 完整保留（Token 感知裁剪）
全量历史 ────────────→ SQLite 持久化（永不丢失）
```

**记忆策略**：
- **Token 感知裁剪**：优先用 tiktoken 精确计数，从最新往回遍历保留近期消息
- **两段式注入**：摘要（早期）+ 完整消息（近期），平衡上下文连贯性与 token 预算
- **自动摘要触发**：消息数超阈值时，用 qwen-turbo 压缩前 60% 消息
- **跨能力上下文**：RAG/Agent/Vision 均支持注入 `conversation_context`，支持多轮追问

---

## 🔌 API 接口

### 对话记忆管理（v2.0 新增）

| 方法 | 端点 | 说明 |
|------|------|------|
| POST | `/conversation/create` | 创建新对话，返回 `conversation_id` |
| GET | `/conversation/{id}` | 获取完整对话（含全部消息） |
| GET | `/conversation/{id}/history` | 获取裁剪后的历史（给 LLM 用） |
| POST | `/conversation/{id}/summarize` | 手动生成/刷新摘要（`force=true` 强制重算） |
| GET | `/conversations` | 列举所有对话（按更新时间倒序） |
| DELETE | `/conversation/{id}` | 删除对话（级联删消息） |
| POST | `/chat` | **统一对话入口**（意图识别 + 路由 + 记忆） |

### 原子能力（向下兼容，均支持可选 `conversation_id`）

| 方法 | 端点 | 说明 |
|------|------|------|
| GET | `/health` | 健康检查（含 env、api_key 状态） |
| POST | `/intent/recognize` | 意图识别 |
| POST | `/rag/ingest` | 导入 PDF 到向量库 |
| POST | `/rag/ask` | RAG 问答（从已导入 collection 检索） |
| POST | `/rag/ask_with_pdf` | 一次性 RAG（上传 PDF + 提问，不持久化） |
| POST | `/agent/analyze` | 数据分析（上传 CSV + 自然语言） |
| POST | `/vision/extract` | 图片信息提取（上传图片 + 问题） |

### 统一对话入口示例

```bash
# 首次对话（无 conversation_id，自动创建）
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "员工手册里病假最多几天？"}'

# 多轮对话（带上返回的 conversation_id）
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"conversation_id": "abc123", "question": "那事假呢？"}'
```

---

## ⚙️ 配置项说明

所有配置项均可通过环境变量覆盖，定义在 `backend/config.py`。

| 环境变量 | 默认值 | 说明 |
|---------|--------|------|
| `DASHSCOPE_API_KEY` | `""` | **必填**，通义千问密钥 |
| `LLM_MODEL` | `qwen-max` | 主对话/RAG/Agent 模型 |
| `INTENT_MODEL` | `qwen-turbo` | 意图识别模型（轻量省成本） |
| `VISION_MODEL` | `qwen-vl-max` | 视觉模型 |
| `EMBEDDING_MODEL` | `text-embedding-v2` | 向量嵌入模型 |
| `CHROMA_PERSIST_DIR` | `.chroma` | 向量库根目录 |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | `800` / `120` | RAG 分块参数 |
| `RETRIEVAL_K` | `4` | RAG 检索条数 |
| `MEMORY_DB_PATH` | `.memory/conversations.db` | SQLite 路径 |
| `MEMORY_MAX_TOKENS` | `4000` | 历史注入 prompt 的 token 上限 |
| `MEMORY_MAX_TURNS` | `20` | 保留的最近轮次上限 |
| `MEMORY_SUMMARY_ENABLED` | `true` | 是否启用自动摘要 |
| `MEMORY_SUMMARY_MODEL` | `qwen-turbo` | 摘要模型 |
| `CONFIDENCE_THRESHOLD` | `0.65` | 意图低置信度阈值 |
| `API_HOST` / `API_PORT` | `0.0.0.0` / `8000` | 后端监听 |
| `ENV` | `development` | 环境标识 |

---

## 🔍 全链路 Trace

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

**错误自动分类**：`config_error` / `input_error` / `timeout` / `rate_limit` / `system_error`，便于快速定位问题域。

---

## 💡 使用场景

| 场景 | 说明 |
|------|------|
| **企业知识库问答** | 上传员工手册/技术文档，自然语言提问，答案带引用页码 |
| **业务数据分析** | 上传业务 CSV，自然语言查询，自动生成图表 |
| **文档信息提取** | 上传发票/合同/证件，自动提取关键字段为结构化数据 |
| **多轮连续对话** | 跨轮次的追问与上下文延续（「那事假呢？」「画成饼图」） |

---

## 📈 性能指标

| 指标 | 参考 |
|------|------|
| 意图识别响应 | < 1 秒（qwen-turbo） |
| RAG 检索 + 生成 | < 3 秒 |
| 数据分析生成 | < 10 秒（复杂查询可能更长） |
| 视觉提取 | < 5 秒 |
| 多轮对话记忆裁剪 | 毫秒级（SQLite + 内存计算） |

---

## 🛡️ 安全与合规

- ✅ API Key 通过环境变量管理，不硬编码（`.env` 已 gitignore）
- ✅ CORS 配置支持跨域访问
- ✅ 文件上传类型校验
- ✅ 全链路日志记录与错误分类
- ⚠️ Agent `exec` 执行未沙箱化（生产环境待加固，详见 `agent_service.py`）

---

## 📐 设计文档

| 文档 | 说明 |
|------|------|
| [`docs/PROJECT_INDEX.md`](docs/PROJECT_INDEX.md) | 项目索引，新人上手导航（一篇文章看懂全局） |
| [`docs/memory-refactor-v2.md`](docs/memory-refactor-v2.md) | v2.0 多轮对话记忆重构完整设计文档 |
| [`docs/intent-cascade-design.md`](docs/intent-cascade-design.md) | 意图识别三层级联优化方案 |

---

## 🗺️ 后续规划

- [ ] 意图识别级联优化（规则快通道 + Embedding 匹配 + 低置信兜底，见设计文档）
- [ ] Agent 代码执行沙箱化（Docker / RestrictedPython）
- [ ] 引入 Redis 缓存层（热对话缓存 + 计算结果复用）
- [ ] 流式输出（SSE）支持
- [ ] 用户认证与权限管理
- [ ] Docker 容器化部署

---

## 📄 许可证

本项目采用 MIT 许可证。

---

## 🙏 致谢

- [LangChain](https://www.langchain.com/) — AI 应用开发框架
- [FastAPI](https://fastapi.tiangolo.com/) — 现代 Web API 框架
- [Streamlit](https://streamlit.io/) — 数据应用框架
- [ChromaDB](https://www.trychroma.com/) — 向量数据库
- [DashScope](https://dashscope.aliyun.com/) — 通义千问 API

---

**Made with ❤️ and AI**
