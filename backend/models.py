"""
models.py — 对话记忆数据模型

定义 Conversation、Message 等核心数据结构，
与 intent_service.py 中的 IntentResult / IntentSlots 风格对齐，
均使用 Pydantic BaseModel 保证类型安全。
"""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


# ─────────────────────────────────────────────────────────────
# Message 模型
# ─────────────────────────────────────────────────────────────

class Message(BaseModel):
    """单条对话消息。
    
    字段说明：
    - id: 数据库自增 ID（新建时可为 None）
    - role: 角色（user / assistant / system）
    - content: 消息正文
    - intent: 消息对应的意图类型（如 rag_qa / data_agent / ...）
    - metadata: 扩展元数据（JSON 对象）
    - created_at: 消息创建时间（ISO 8601 字符串）
    """
    id: Optional[int] = None
    role: Literal["user", "assistant", "system"]
    content: str
    intent: str = ""
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())


# ─────────────────────────────────────────────────────────────
# Conversation 模型
# ─────────────────────────────────────────────────────────────

class Conversation(BaseModel):
    """完整对话对象。
    
    字段说明：
    - id: 对话唯一标识（UUID 字符串）
    - title: 对话标题（可由首条消息自动生成）
    - messages: 消息列表
    - summary: 对话摘要（由 LLM 压缩早期消息生成）
    - created_at: 创建时间
    - updated_at: 最后更新时间
    """
    id: str
    title: str = ""
    messages: List[Message] = Field(default_factory=list)
    summary: str = ""
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now().isoformat())


# ─────────────────────────────────────────────────────────────
# Conversation 列表项（轻量化，不含完整 messages）
# ─────────────────────────────────────────────────────────────

class ConversationListItem(BaseModel):
    """对话列表项（不包含完整消息内容，减少传输量）。
    
    字段说明：
    - id: 对话 ID
    - title: 对话标题
    - message_count: 消息数量
    - summary: 对话摘要（如果有）
    - created_at: 创建时间
    - updated_at: 最后更新时间
    """
    id: str
    title: str = ""
    message_count: int = 0
    summary: str = ""
    created_at: str = ""
    updated_at: str = ""


# ─────────────────────────────────────────────────────────────
# API 请求/响应模型
# ─────────────────────────────────────────────────────────────

class ConversationCreateRequest(BaseModel):
    """创建对话请求。"""
    title: str = ""


class ConversationCreateResponse(BaseModel):
    """创建对话响应。"""
    conversation_id: str
    title: str
    created_at: str


class ChatRequest(BaseModel):
    """统一对话请求。
    
    字段说明：
    - conversation_id: 对话 ID（为 None 时自动创建新对话）
    - question: 用户输入
    - tags: Trace 标签
    """
    conversation_id: Optional[str] = None
    question: str
    tags: List[str] = Field(default_factory=list)


class ChatResponse(BaseModel):
    """统一对话响应。
    
    字段说明：
    - conversation_id: 所属对话 ID
    - intent: 识别出的意图列表
    - confidence: 意图置信度
    - route_description: 路由描述
    - answer: AI 回复内容
    - citations: 引用来源（RAG 模式）
    - code: 生成的代码（Agent 模式）
    - chart: 图表路径（Agent 模式）
    - contract: 结构化数据（Vision 模式）
    - trace: 全链路 Trace 数据
    """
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


class ConversationHistoryResponse(BaseModel):
    """对话历史响应（给 LLM 用的裁剪版）。"""
    conversation_id: str
    summary: str = ""
    messages: List[Message] = Field(default_factory=list)
    total_tokens_estimate: int = 0
