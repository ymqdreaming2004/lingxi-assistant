# 灵犀（Lingxi）多轮对话记忆管理模块重构文档 v2.0

> **重构日期**：2026-06-23  
> **重构范围**：FastAPI 后端 + Streamlit 前端  
> **核心目标**：从零建立完整的 Session/Conversation 管理体系，前端通过 `conversation_id` 与服务端交互

---

## 目录

1. [重构背景](#1-重构背景)
2. [架构对比](#2-架构对比)
3. [变更清单](#3-变更清单)
4. [核心实现](#4-核心实现)
   - [4.1 数据模型层 (`backend/models.py`)](#41-数据模型层)
   - [4.2 配置扩展 (`backend/config.py`)](#42-配置扩展)
   - [4.3 数据库层 (`backend/memory_db.py`)](#43-数据库层)
   - [4.4 核心记忆服务 (`backend/services/memory_service.py`)](#44-核心记忆服务)
   - [4.5 能力路由注入上下文](#45-能力路由注入上下文)
   - [4.6 API 端点 (`backend/main.py`)](#46-api-端点)
   - [4.7 前端对话管理 UI (`frontend/app.py`)](#47-前端对话管理-ui)
5. [启动指南](#5-启动指南)
6. [后续演进方向](#6-后续演进方向)

---

## 1. 重构背景

### 1.1 重构前的问题

| 维度 | 重构前状态 | 问题严重度 |
|------|-----------|-----------|
| **存储** | `st.session_state.messages` 纯内存 `list[dict]` | 🔴 刷新即丢失 |
| **覆盖范围** | 仅 `general_answer()` 使用历史 | 🟡 RAG/Agent/Vision 无法追问 |
| **上下文窗口** | 硬编码 `chat_history[-10:]` | 🟡 无 token 感知，可能超限 |
| **数据模型** | ad-hoc dict，无校验 | 🟡 无类型安全 |
| **后端 API** | 完全无状态，无 `conversation_id` | 🔴 前后端分离架构下无法多轮 |
| **记忆策略** | 无 | 🔴 无剪枝、无摘要 |

### 1.2 重构前核心代码（问题诊断）

**chatbot.py 中的 ad-hoc 消息存储：**
```python
# 重构前 — chatbot.py 第 393-396 行
def init_session_state():
    if "messages" not in st.session_state:
        st.session_state.messages = []  # 纯内存，刷新即丢

# 重构前 — chatbot.py 第 372-386 行
def general_answer(question: str, chat_history: List[Dict]) -> str:
    """普通问答（带上下文）"""
    llm = ChatTongyi(model=Config.LLM_MODEL, temperature=0.7)
    messages = []
    for msg in chat_history[-10:]:  # ⚠️ 硬编码 10 轮，无 token 感知
        if msg["role"] == "user":
            messages.append(HumanMessage(content=msg["content"]))
        else:
            messages.append(AIMessage(content=msg["content"]))
    messages.append(HumanMessage(content=question))
    resp = llm.invoke(messages)
    return resp.content
```

**后端 API 完全无状态：**
```python
# 重构前 — backend/main.py
# 所有端点都没有 conversation_id 概念

@app.post("/intent/recognize")
def recognize_intent(req: IntentRequest):
    # ⚠️ 每次调用完全独立，无法关联上下文
    ...

@app.post("/rag/ask")
def rag_ask(req: RagAskRequest):
    # ⚠️ RAG 检索与之前对话毫无关系
    ...

@app.post("/agent/analyze")
async def agent_analyze(...):
    # ⚠️ 数据分析无法追问"再按月份分组看看"
    ...
```

---

## 2. 架构对比

### 2.1 重构前架构

```
┌─────────────────────┐
│  chatbot.py         │
│  st.session_state   │  ← 纯内存，刷新丢失，无持久化
│  .messages = [...]  │
│                     │
│  general_answer()   │  ← 只有这个函数用历史（硬编码10轮）
│  rag_answer()       │  ← 无状态
│  agent_answer()     │  ← 无状态
│  vision_answer()    │  ← 无状态
└─────────────────────┘

┌─────────────────────┐
│  backend/main.py    │
│  所有 API 无状态    │  ← 没有 conversation_id
│  没有记忆端点      │
└─────────────────────┘
```

### 2.2 重构后架构

```
┌──────────────────────────────────────────────────────────────┐
│                    frontend/app.py                            │
│  ┌─────────────────────┐  ┌──────────────────────────────┐  │
│  │ 侧边栏               │  │ 对话区                        │  │
│  │ ├ 对话列表 (CRUD)    │  │ ├ 消息渲染                    │  │
│  │ ├ 新建/删除对话      │  │ ├ 意图徽章展示                │  │
│  │ └ 文件上传           │  │ └ 聊天输入                    │  │
│  └─────────────────────┘  └──────────────────────────────┘  │
│         │  HTTP (conversation_id)                              │
└─────────┼────────────────────────────────────────────────────┘
          │
          ▼
┌──────────────────────────────────────────────────────────────┐
│                    backend/main.py (FastAPI)                   │
│                                                               │
│  ┌─────────────────────────────────────────────────────┐     │
│  │              MemoryService                            │     │
│  │  ├ create_conversation()     → UUID                   │     │
│  │  ├ add_message()             → Message               │     │
│  │  ├ get_history()             → 裁剪后消息+摘要        │     │
│  │  ├ get_or_create_summary()   → LLM 压缩早期对话       │     │
│  │  ├ build_context()           → 格式化上下文文本       │     │
│  │  ├ list_conversations()      → 对话列表               │     │
│  │  ├ delete_conversation()     → 级联删除               │     │
│  │  └ _trim_by_tokens()         → Token 感知裁剪         │     │
│  └──────────────────┬──────────────────────────────────┘     │
│                     │  SQLite3                                 │
│  ┌──────────────────▼──────────────────────────────────┐     │
│  │  .memory/conversations.db                            │     │
│  │  ├ conversations 表                                  │     │
│  │  └ messages 表 (FOREIGN KEY → conversations.id)     │     │
│  └─────────────────────────────────────────────────────┘     │
│                                                               │
│  API 端点:                                                    │
│  ├ POST /chat              ← 🎯 统一对话入口                   │
│  ├ POST /conversation/create                                 │
│  ├ GET  /conversation/{id}                                   │
│  ├ GET  /conversation/{id}/history                           │
│  ├ POST /conversation/{id}/summarize                         │
│  ├ GET  /conversations                                       │
│  ├ DELETE /conversation/{id}                                 │
│  ├ POST /intent/recognize    (+conversation_id)              │
│  ├ POST /rag/ask             (+conversation_id)              │
│  ├ POST /agent/analyze       (+conversation_id)              │
│  └ POST /vision/extract      (+conversation_id)              │
└──────────────────────────────────────────────────────────────┘
```

### 2.3 数据流对比

#### 重构前：单次请求
```
用户输入 → intent识别 → 路由到能力 → 返回结果
                                  ↑
                         完全不感知历史上下文
```

#### 重构后：多轮对话
```
用户输入 → POST /chat {conversation_id, question}
              │
              ├─ 1. 无 conversation_id → 自动创建新对话
              ├─ 2. 添加用户消息到 SQLite
              ├─ 3. 意图识别
              ├─ 4. build_context(conversation_id)
              │      ├─ get_history() → Token感知裁剪
              │      └─ 摘要 → 作为 system message
              ├─ 5. 路由到能力（注入 conversation_context）
              │      ├─ RAG prompt: [对话上下文] + [文档内容] + [问题]
              │      ├─ Agent prompt: [对话上下文] + [DataFrame元信息] + [问题]
              │      └─ Vision prompt: [对话上下文] + [图片] + [问题]
              ├─ 6. 添加助手回复到 SQLite
              ├─ 7. 检查 needs_summary() → 触发自动摘要
              └─ 8. 返回 ChatResponse
```

---

## 3. 变更清单

| # | 文件 | 操作 | 说明 |
|---|------|------|------|
| 1 | `backend/models.py` | **新建** | `Message`、`Conversation`、`ChatRequest/Response` 等 Pydantic 模型 |
| 2 | `backend/memory_db.py` | **新建** | SQLite 数据库初始化（2 表 + 3 索引） |
| 3 | `backend/services/memory_service.py` | **新建** | 核心记忆服务（~280 行） |
| 4 | `backend/config.py` | 修改 | 新增 6 个记忆配置项 |
| 5 | `backend/services/__init__.py` | 修改 | 导出 `MemoryService` |
| 6 | `backend/services/rag_service.py` | 修改 | `generate()`/`ask()`/`ask_with_pdf()` 注入对话上下文 |
| 7 | `backend/services/agent_service.py` | 修改 | `_generate_code()`/`analyze()` 注入对话上下文 |
| 8 | `backend/services/vision_service.py` | 修改 | `extract()` 注入对话上下文 |
| 9 | `backend/main.py` | 修改 | 新增 8 个端点，4 个原有端点扩展 |
| 10 | `frontend/app.py` | 修改 | 完整重写为对话管理 UI |
| 11 | `requirements.txt` ×2 | 修改 | 添加 `tiktoken>=0.5.0` |

---

## 4. 核心实现

### 4.1 数据模型层

**文件**：`backend/models.py`（新建）

```python
from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

class Message(BaseModel):
    """单条对话消息"""
    id: Optional[int] = None
    role: Literal["user", "assistant", "system"]
    content: str
    intent: str = ""                              # 消息对应的意图类型
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())

class Conversation(BaseModel):
    """完整对话对象"""
    id: str                                       # UUID
    title: str = ""
    messages: List[Message] = Field(default_factory=list)
    summary: str = ""                             # LLM 生成的对话摘要
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now().isoformat())

class ConversationListItem(BaseModel):
    """对话列表项（不含完整消息，减少传输量）"""
    id: str
    title: str = ""
    message_count: int = 0
    summary: str = ""
    created_at: str = ""
    updated_at: str = ""

class ChatRequest(BaseModel):
    """统一对话请求"""
    conversation_id: Optional[str] = None         # None 时自动创建
    question: str
    tags: List[str] = Field(default_factory=list)

class ChatResponse(BaseModel):
    """统一对话响应"""
    conversation_id: str
    intent: List[str] = Field(default_factory=list)
    confidence: float = 0.0
    route_description: str = ""
    answer: str = ""
    citations: list = Field(default_factory=list)
    code: str = ""
    chart: Optional[str] = None
    contract: dict = Field(default_factory=dict)
    trace: dict = Field(default_factory=dict)
```

**对比重构前：**
```python
# 重构前 — chatbot.py：完全没有数据模型
# 消息是裸 dict：
st.session_state.messages = [
    {"role": "user", "content": "hello"},
    {"role": "assistant", "content": "hi"}
]
# 无类型校验，无 conversation 概念，无持久化
```

---

### 4.2 配置扩展

**文件**：`backend/config.py`

```python
# ── 新增记忆模块配置（6 个环境变量可控的配置项）──

memory_max_tokens: int = 4000
"""对话历史注入 prompt 的最大 token 数（含摘要）。"""

memory_max_turns: int = 20
"""保留的最近轮次上限（每轮 = user + assistant 各一条）。"""

memory_db_path: str = ".memory/conversations.db"
"""SQLite 数据库文件路径。"""

memory_summary_enabled: bool = True
"""是否启用对话自动摘要功能。"""

memory_summary_model: str = "qwen-turbo"
"""生成摘要使用的模型（推荐轻量级，节省成本）。"""

memory_summary_max_chars: int = 200
"""摘要的最大字符数。"""
```

**对比重构前：**
```python
# 重构前 — 完全没有记忆相关配置
# chatbot.py 的 Config 类只有模型名称和 RAG 参数
# chatbot.py 第 40-63 行:
class Config:
    LLM_MODEL = "qwen-max"
    INTENT_MODEL = "qwen-turbo"
    CHUNK_SIZE = 800
    # ... 没有任何记忆配置
```

---

### 4.3 数据库层

**文件**：`backend/memory_db.py`（新建）

```sql
-- SQLite 表结构（零外部依赖，Python 内置 sqlite3）

CREATE TABLE IF NOT EXISTS conversations (
    id          TEXT PRIMARY KEY,
    title       TEXT DEFAULT '',
    summary     TEXT DEFAULT '',
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id   TEXT NOT NULL,
    role              TEXT NOT NULL,
    content           TEXT NOT NULL,
    intent            TEXT DEFAULT '',
    metadata          TEXT DEFAULT '{}',
    created_at        TEXT NOT NULL,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
);

-- 索引
CREATE INDEX IF NOT EXISTS idx_messages_conv_id ON messages(conversation_id);
CREATE INDEX IF NOT EXISTS idx_messages_created ON messages(created_at);
CREATE INDEX IF NOT EXISTS idx_conversations_updated ON conversations(updated_at DESC);
```

**对比重构前：** 完全不存在任何持久化存储层。

---

### 4.4 核心记忆服务

**文件**：`backend/services/memory_service.py`（新建，~280 行）

#### 4.4.1 类结构

```python
class MemoryService:
    def __init__(self, config=None):
        # 数据库初始化 + tiktoken 编码器 + 摘要 LLM（延迟初始化）

    # ── 数据库连接 ──
    def _get_db(self) -> sqlite3.Connection

    # ── Token 计数 ──
    def _count_tokens(self, text: str) -> int
    def _estimate_total_tokens(self, messages, summary) -> int

    # ── 对话 CRUD ──
    def create_conversation(self, title="") -> str
    def add_message(self, conv_id, role, content, intent, metadata) -> Message
    def get_conversation(self, conv_id) -> Optional[Conversation]
    def list_conversations(self, limit=20) -> List[ConversationListItem]
    def delete_conversation(self, conv_id) -> bool

    # ── 历史管理（核心）──
    def _trim_by_tokens(self, messages, max_tokens) -> List[Message]
    def get_history(self, conv_id, max_tokens, max_turns) -> Dict
    def build_context(self, conv_id) -> str  # 🎯 对外核心 API

    # ── 摘要生成 ──
    def needs_summary(self, conv_id) -> bool
    def get_or_create_summary(self, conv_id, force=False) -> str
    def _generate_summary(self, messages) -> str
```

#### 4.4.2 Token 感知裁剪（核心算法）

```python
def _trim_by_tokens(self, messages: List[Message], max_tokens: int) -> List[Message]:
    """按 token 预算截断消息列表（保留最新的消息）。

    从最新往最早方向遍历，直到累计 token 数超过预算。
    """
    if not messages:
        return []

    kept: List[Message] = []
    total = 0

    # 从最新往最早遍历（确保保留最近的消息）
    for msg in reversed(messages):
        msg_tokens = self._count_tokens(msg.content) + 4  # +4 为 role 标记开销
        if total + msg_tokens > max_tokens:
            break
        kept.insert(0, msg)
        total += msg_tokens

    # 兜底：确保至少保留最后一对问答（user + assistant）
    if not kept and messages:
        last_user_idx = -1
        for i in range(len(messages) - 1, -1, -1):
            if messages[i].role == "user":
                last_user_idx = i
                break
        if last_user_idx >= 0:
            kept = messages[last_user_idx:]

    return kept

def _count_tokens(self, text: str) -> int:
    """优先 tiktoken 精确计数，不可用时降级为字符数 / 2 估算。"""
    if self._enc is not None:
        try:
            return len(self._enc.encode(text))
        except Exception:
            pass
    return max(1, len(text) // 2)
```

**对比重构前：**
```python
# 重构前 — chatbot.py 第 378 行
for msg in chat_history[-10:]:  # ⚠️ 硬编码 10 条，完全不感知 token 数
```

#### 4.4.3 对话上下文构建（对外核心 API）

```python
def build_context(self, conversation_id: str) -> str:
    """构建对话上下文文本，用于注入各能力 prompt。

    格式：
    [对话历史摘要]
    用户此前询问了员工手册中的请假规定...
    [最近对话]
    用户: 病假最多几天？
    助手: 根据手册第12页，每年可休15天带薪病假。
    """
    history = self.get_history(conversation_id)
    parts = []

    if history["summary"]:
        parts.append(f"[对话历史摘要]\n{history['summary']}")

    if history["messages"]:
        lines = ["[最近对话]"]
        for msg in history["messages"]:
            role_label = "用户" if msg.role == "user" else "助手"
            lines.append(f"{role_label}: {msg.content}")
        parts.append("\n".join(lines))

    return "\n\n".join(parts) if parts else ""
```

#### 4.4.4 LLM 摘要生成

```python
def _generate_summary(self, messages: List[Message]) -> str:
    """调用 LLM 对早期消息生成摘要。

    策略：
    - 只摘要前 60% 的消息（保留最近的完整对话）
    - 调用 qwen-turbo（轻量模型，低成本）
    - LLM 失败时降级为简单统计
    """
    if not messages:
        return ""

    # 取前 60% 的消息生成摘要
    split_idx = max(1, int(len(messages) * 0.6))
    to_summarize = messages[:split_idx]

    # 构造对话文本
    conversation_text = "\n".join([
        f"{'用户' if m.role == 'user' else '助手'}: {m.content}"
        for m in to_summarize
    ])

    prompt = f"""请将以下对话历史压缩为一段简洁的摘要（不超过{self.cfg.memory_summary_max_chars}字）。
只保留关键信息：用户问过什么、得到了什么答案、做出了什么决策。
不要包含无关的闲聊和问候语。

对话历史：
{conversation_text}

摘要："""

    try:
        llm = self._get_summary_llm()
        resp = llm.invoke(prompt)
        summary = resp.content if isinstance(resp.content, str) else str(resp.content)
        return summary.strip()
    except Exception:
        # 降级：简单统计
        return f"用户与助手进行了{len(to_summarize)}轮对话。"

def needs_summary(self, conversation_id: str) -> bool:
    """自动摘要触发条件：
    1. 摘要功能已启用
    2. 消息数 > max_turns（默认 20 条 = 10 轮）
    3. 尚未生成摘要，或消息数量翻倍后需要刷新
    """
    if not self.cfg.memory_summary_enabled:
        return False
    conv = self.get_conversation(conversation_id)
    if conv is None or len(conv.messages) <= self.cfg.memory_max_turns:
        return False
    if not conv.summary:
        return True
    if len(conv.messages) > self.cfg.memory_max_turns * 3:
        return True
    return False
```

**对比重构前：** 完全不存在摘要机制。

---

### 4.5 能力路由注入上下文

#### 4.5.1 RAG 服务

**文件**：`backend/services/rag_service.py`

```python
# 重构后 — generate() 方法
def generate(self, question: str, context: str,
             conversation_context: str = "",    # 🆕 新增参数
             trace: Optional[Trace] = None) -> str:

    # 注入对话上下文
    conv_section = ""
    if conversation_context:
        conv_section = (
            f"[对话上下文]\n"
            f"以下是用户之前与助手的对话，当前问题是此对话的延续：\n"
            f"{conversation_context}\n\n"
        )

    prompt = f"""{conv_section}根据以下文档内容回答问题。

文档内容：
{context}

问题：{question}

要求：
1. 只根据文档内容回答，不要编造
2. 如果文档中没有相关信息，请说"文档中未找到相关信息"
3. 在答案中标注来源（如"根据文档第X页..."）
4. 如果问题涉及对话上下文中提到的内容，请结合上下文理解问题"""
    if conversation_context:
        prompt += "\n5. 注意：用户的问题可能是对之前检索结果的追问，请结合对话上下文理解"
    # ...

# ask() 和 ask_with_pdf() 同样新增 conversation_context 参数并透传
```

**对比重构前：**
```python
# 重构前 — rag_service.py 第 166-201 行
def generate(self, question: str, context: str, trace=None) -> str:
    # ⚠️ 完全没有 conversation_context
    prompt = f"""根据以下文档内容回答问题。

文档内容：
{context}

问题：{question}
..."""
```

#### 4.5.2 Agent 服务

**文件**：`backend/services/agent_service.py`

```python
# 重构后 — _generate_code() 方法
def _generate_code(self, df_meta: Dict[str, Any], question: str,
                   conversation_context: str = "") -> str:   # 🆕 新增参数

    conv_section = ""
    if conversation_context:
        conv_section = (
            f"[对话上下文]\n"
            f"以下是用户之前的对话，当前问题是此对话的延续：\n"
            f"{conversation_context}\n\n"
        )

    prompt = f"""{conv_section}你是数据分析专家。根据以下 DataFrame 元信息和用户问题，生成 Pandas 代码。

DataFrame 元信息：
- shape: {df_meta['shape']}
- columns: {df_meta['columns']}
- ...

用户问题：{question}

要求：
1. 只输出 Python 代码，不要解释
...
"""
    if conversation_context:
        prompt += "\n6. 如果问题涉及对话上下文中提到的分析步骤或结果，请参考上下文理解用户意图"
    # ...

# analyze() 和 analyze_csv() 同样新增参数并透传
```

**对比重构前：**
```python
# 重构前 — agent_service.py 第 62-89 行
def _generate_code(self, df_meta, question):
    # ⚠️ 完全没有对话上下文
    prompt = f"""你是数据分析专家。根据以下 DataFrame 元信息和用户问题，生成 Pandas 代码。
...
用户问题：{question}
..."""
```

#### 4.5.3 Vision 服务

**文件**：`backend/services/vision_service.py`

```python
# 重构后 — extract() 方法
def extract(self, image_path: str, question: str,
            conversation_context: str = "",     # 🆕 新增参数
            trace=None) -> Dict[str, Any]:

    conv_section = ""
    if conversation_context:
        conv_section = (
            f"[对话上下文]\n"
            f"以下是用户之前的对话，当前问题是此对话的延续：\n"
            f"{conversation_context}\n\n"
        )

    prompt = (
        f"{conv_section}你是识图助手。请根据图片内容回答：{question}\n"
        '请严格输出 JSON：{"summary": "图片内容概述", ...}'
    )
    if conversation_context:
        prompt += "\n注意：用户的问题可能是对之前图片识别结果的追问，请结合对话上下文理解。"
    # ...
```

---

### 4.6 API 端点

**文件**：`backend/main.py`

#### 4.6.1 新增端点总览

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/conversation/create` | 创建新对话，返回 `conversation_id` |
| `GET` | `/conversation/{id}` | 获取完整对话（含所有消息） |
| `GET` | `/conversation/{id}/history` | 获取裁剪后的历史（给 LLM 用） |
| `POST` | `/conversation/{id}/summarize` | 手动触发摘要生成 |
| `GET` | `/conversations` | 列举所有对话（列表视图） |
| `DELETE` | `/conversation/{id}` | 删除对话及所有消息 |
| `POST` | `/chat` | 🎯 **统一对话入口** |

#### 4.6.2 统一对话入口 `/chat`（核心端点）

```python
@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    """
    流程：
    1. 无 conversation_id → 自动创建新对话
    2. 添加用户消息到 SQLite
    3. 意图识别
    4. 构建对话上下文（build_context → 摘要 + 最近历史）
    5. 路由到对应能力（RAG / Agent / Vision / General）
    6. 添加助手回复到 SQLite
    7. 检查 needs_summary() → 触发自动摘要
    8. 返回统一 ChatResponse
    """
    trace = Trace("chat", tags=req.tags)
    memory = get_memory_service()

    # Step 1: 确保对话存在
    conversation_id = req.conversation_id
    if not conversation_id:
        conversation_id = memory.create_conversation()

    # Step 2: 添加用户消息
    memory.add_message(conversation_id, "user", req.question)

    # Step 3: 意图识别
    intent_result = get_intent_service().recognize(req.question)

    # Step 4: 构建对话上下文（摘要 + 最近历史）
    conversation_context = _get_conversation_context(conversation_id)

    # Step 5-6: 路由 + 生成回复（注入 conversation_context）
    for intent in intent_result.intent:
        if intent == "rag_qa":
            result = rag_service.ask(req.question,
                conversation_context=conversation_context, ...)
        elif intent == "data_agent":
            # 需要 CSV 文件，走 /agent/analyze
            ...
        elif intent == "vision_extract":
            # 需要图片，走 /vision/extract
            ...
        else:  # general
            # 构建带历史的 LangChain messages
            history = memory.get_history(conversation_id)
            # 摘要作为 system message 注入
            if history["summary"]:
                messages.append(HumanMessage(
                    content=f"[对话历史摘要]\n{history['summary']}"
                ))
            # 最近消息完整保留
            for msg in history["messages"][:-1]:
                ...
            resp = llm.invoke(messages)

    # Step 6: 添加助手回复
    memory.add_message(conversation_id, "assistant", full_answer,
                       intent=",".join(intent_result.intent))

    # Step 7: 自动摘要检查
    _maybe_summarize(conversation_id)

    return ChatResponse(
        conversation_id=conversation_id,
        intent=intent_result.intent,
        confidence=intent_result.confidence,
        answer=full_answer,
        trace=trace.dump(),
    )
```

**对比重构前：**
```python
# 重构前 — backend/main.py：完全没有 /chat 端点
# 每个能力端点独立调用，互不感知
# 前端需要自行组合意图识别 + 路由 + 结果处理

# 重构前 — chatbot.py process_user_message() (第472行)：
def process_user_message(user_input: str) -> str:
    # ⚠️ 所有逻辑耦合在 Streamlit 里
    # ⚠️ 只有 general_answer 使用历史
    # ⚠️ RAG/Agent/Vision 完全无状态
    intent_result = recognize_intent(user_input)
    for intent in intent_result.intent:
        if intent == "rag_qa":
            result = rag_answer(user_input, files["pdf_chunks"])  # 无历史
        elif intent == "data_agent":
            result = agent_answer(files["csv_df"], user_input)     # 无历史
        elif intent == "vision_extract":
            result = vision_answer(files["image_path"], user_input) # 无历史
        else:
            answer = general_answer(user_input, st.session_state.messages) # 仅这个有
```

#### 4.6.3 辅助函数

```python
def _get_conversation_context(conversation_id: Optional[str]) -> str:
    """统一获取对话上下文（无对话时返回空字符串）。"""
    if not conversation_id:
        return ""
    try:
        memory = get_memory_service()
        return memory.build_context(conversation_id)
    except Exception:
        return ""

def _maybe_summarize(conversation_id: Optional[str]):
    """自动触发生成摘要（失败不影响主流程）。"""
    if not conversation_id:
        return
    try:
        memory = get_memory_service()
        if memory.needs_summary(conversation_id):
            memory.get_or_create_summary(conversation_id)
    except Exception:
        pass  # 摘要失败不影响主流程
```

#### 4.6.4 原有端点向下兼容改造

```python
# 所有原有端点均新增 conversation_id 可选参数

class IntentRequest(BaseModel):
    question: str
    conversation_id: Optional[str] = None    # 🆕 新增
    tags: List[str] = []

class RagAskRequest(BaseModel):
    question: str
    collection: str = "default"
    k: int = 4
    conversation_id: Optional[str] = None    # 🆕 新增
    tags: List[str] = []

# /rag/ask_with_pdf、/agent/analyze、/vision/extract 同样方式新增
```

---

### 4.7 前端对话管理 UI

**文件**：`frontend/app.py`（完整重写）

#### 4.7.1 对话列表侧边栏

```python
def render_sidebar():
    with st.sidebar:
        # ── 对话管理 ──
        st.header("💬 对话列表")

        # 新建对话
        if st.button("➕ 新建对话", ...):
            conv_id = create_conversation()  # POST /conversation/create
            st.session_state.conversation_id = conv_id
            st.session_state.messages = []

        # 对话列表（高亮当前对话）
        conversations = st.session_state.conversations
        for conv in conversations:
            is_active = conv_id == st.session_state.conversation_id
            # 🔵 标记当前活跃对话
            btn_label = f"{'🔵 ' if is_active else ''}{title} ({msg_count}条)"
            if st.button(btn_label, ...):
                load_messages(conv_id)  # GET /conversation/{id}
            # 🗑️ 删除按钮
            if st.button("🗑️", ...):
                delete_conversation_api(conv_id)  # DELETE /conversation/{id}
```

**对比重构前：**
```python
# 重构前 — frontend/app.py：完全没有对话列表
# 每次访问都是独立的一次性请求
# 没有 conversation_id 概念
```

#### 4.7.2 消息处理函数

```python
def handle_user_input(prompt: str):
    """处理用户输入 — 智能路由到 /chat 或专用端点。"""
    # 1. 添加到本地显示
    st.session_state.messages.append({
        "role": "user", "content": prompt, "created_at": datetime.now().isoformat()
    })

    # 2. 意图识别
    intent_result = _recognize_intent(prompt)

    # 3. 智能路由
    if "data_agent" in intents and csv_uploaded:
        answer = _call_agent(prompt, conv_id)      # POST /agent/analyze
    elif "rag_qa" in intents and pdf_uploaded:
        answer = _call_rag(prompt, conv_id)         # POST /rag/ask_with_pdf
    elif "vision_extract" in intents and img_uploaded:
        answer = _call_vision(prompt, conv_id)      # POST /vision/extract
    else:
        result = send_chat(prompt, conv_id)         # POST /chat (统一入口)

    # 4. 刷新对话列表
    load_conversations()
```

---

## 5. 启动指南

### 5.1 安装依赖

```bash
# 安装新依赖（tiktoken 用于 token 计数）
pip install tiktoken>=0.5.0
```

### 5.2 启动服务

```bash
# 终端 1：启动后端 API 服务
cd backend
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload

# 终端 2：启动前端 Streamlit
streamlit run frontend/app.py
```

### 5.3 API 测试

```bash
# 1. 创建对话
curl -X POST http://localhost:8000/conversation/create \
  -H "Content-Type: application/json" \
  -d '{"title": "测试对话"}'

# 2. 发送消息（统一入口）
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "你好，帮我介绍一下你们的服务"}'

# 3. 多轮追问（带上 conversation_id）
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"conversation_id": "abc123...", "question": "刚才说的那个功能具体怎么用？"}'

# 4. 查看对话历史
curl http://localhost:8000/conversation/abc123.../history

# 5. 生成摘要
curl -X POST http://localhost:8000/conversation/abc123.../summarize

# 6. 列出所有对话
curl http://localhost:8000/conversations

# 7. 删除对话
curl -X DELETE http://localhost:8000/conversation/abc123...
```

### 5.4 环境变量

```bash
# 记忆模块配置（.env 或环境变量）
MEMORY_MAX_TOKENS=4000         # 对话历史最大 token 数
MEMORY_MAX_TURNS=20            # 保留最近轮次上限
MEMORY_DB_PATH=.memory/conversations.db
MEMORY_SUMMARY_ENABLED=true    # 启用自动摘要
MEMORY_SUMMARY_MODEL=qwen-turbo
MEMORY_SUMMARY_MAX_CHARS=200   # 摘要最大字符数
```

---

## 6. 后续演进方向

当前方案 B 已完成，后续可按需升级到方案 C：

| 能力 | 当前（方案 B） | 演进（方案 C） |
|------|---------------|---------------|
| 存储 | SQLite 单机 | SQLite + ChromaDB 向量库 |
| 记忆范围 | 单次会话 | 跨会话语义检索 |
| 摘要 | 前 60% 消息压缩 | 分层记忆：Working → Episodic → Semantic |
| 记忆检索 | `conversation_id` 精确查询 | 向量相似度检索历史相关知识 |
| 重要性评分 | 无 | LLM 对每条交互评分，自动筛选长期记忆 |

```python
# 方案 C 展望 —— 语义记忆检索
class SemanticMemory:
    """跨会话的向量化长期记忆"""

    def remember(self, message: Message, importance: float):
        """将高重要性消息存入 ChromaDB 向量库"""
        if importance > 0.7:
            embedding = self.embeddings.embed(message.content)
            self.vector_store.add(embedding, metadata={
                "content": message.content,
                "intent": message.intent,
                "timestamp": message.created_at,
            })

    def recall(self, query: str, top_k: int = 3) -> List[str]:
        """语义检索相关的历史记忆"""
        results = self.vector_store.search(query, k=top_k)
        return [r["content"] for r in results]
```
