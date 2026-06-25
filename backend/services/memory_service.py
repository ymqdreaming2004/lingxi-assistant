"""
memory_service.py — 多轮对话记忆管理服务

核心职责：
1. 对话 CRUD（创建/读取/更新/删除）
2. 消息的添加与查询
3. Token 感知的对话历史裁剪
4. 基于 LLM 的对话摘要生成（自动 + 手动）

设计思想：
- 早期消息 → LLM 压缩为摘要（节省 token 预算）
- 近期消息 → 完整保留（保证上下文连贯性）
- 摘要作为 system message 注入 prompt 最前端
"""

import json
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from backend.config import AppConfig, get_config
from backend.memory_db import get_connection, init_db
from backend.models import (
    Conversation,
    ConversationListItem,
    Message,
)


class MemoryService:
    """多轮对话记忆管理服务。

    使用方式：
        service = MemoryService()
        
        # 创建对话
        conv_id = service.create_conversation("技术支持")
        
        # 添加消息
        service.add_message(conv_id, "user", "如何重置密码？", intent="general")
        service.add_message(conv_id, "assistant", "请前往设置页面...")
        
        # 获取历史（自动裁剪 + 摘要）
        history = service.get_history(conv_id, max_tokens=4000)
        
        # 列出对话
        convs = service.list_conversations()
    """

    def __init__(self, config: Optional[AppConfig] = None):
        """初始化记忆服务。

        Args:
            config: 应用配置（默认从环境变量加载）
        """
        self.cfg = config or get_config()

        # 初始化数据库
        self._db_path = self.cfg.memory_db_path
        init_db(self._db_path)

        # 初始化 Token 计数器（延迟导入，避免未安装时报错）
        self._enc = None
        try:
            import tiktoken
            self._enc = tiktoken.get_encoding("cl100k_base")
        except Exception:
            pass  # tiktoken 不可用时降级为字符数估算

        # 摘要 LLM（延迟初始化，按需创建）
        self._summary_llm = None

    # ─────────────────────────────────────────────────────────
    # 数据库连接管理
    # ─────────────────────────────────────────────────────────

    def _get_db(self):
        """获取数据库连接（每次调用返回新连接，调用方负责关闭）。"""
        return get_connection(self._db_path)

    # ─────────────────────────────────────────────────────────
    # Token 计数
    # ─────────────────────────────────────────────────────────

    def _count_tokens(self, text: str) -> int:
        """估算文本的 token 数量。

        优先使用 tiktoken 精确计数，不可用时降级为字符数 / 2 估算。

        Args:
            text: 待估算的文本

        Returns:
            int: 估算的 token 数量
        """
        if self._enc is not None:
            try:
                return len(self._enc.encode(text))
            except Exception:
                pass
        # 降级：中文约 2 字符/token，英文约 4 字符/token，取折中
        return max(1, len(text) // 2)

    def _estimate_total_tokens(self, messages: List[Message], summary: str = "") -> int:
        """估算消息列表 + 摘要的总 token 数。

        Args:
            messages: 消息列表
            summary: 对话摘要（可选）

        Returns:
            int: 估算的 token 数量
        """
        total = self._count_tokens(summary) if summary else 0
        for msg in messages:
            total += self._count_tokens(msg.content)
            # 每条消息额外计 4 token（role 标记等开销）
            total += 4
        return total

    # ─────────────────────────────────────────────────────────
    # 对话 CRUD
    # ─────────────────────────────────────────────────────────

    def create_conversation(self, title: str = "") -> str:
        """创建新对话。

        Args:
            title: 对话标题（可选，可由首条消息自动生成）

        Returns:
            str: 新对话的 conversation_id（UUID）
        """
        conv_id = uuid.uuid4().hex
        now = datetime.now().isoformat()

        db = self._get_db()
        try:
            db.execute(
                "INSERT INTO conversations (id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (conv_id, title, now, now),
            )
            db.commit()
            return conv_id
        finally:
            db.close()

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        intent: str = "",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Message:
        """向对话添加一条消息。

        Args:
            conversation_id: 对话 ID
            role: 角色（user / assistant / system）
            content: 消息内容
            intent: 消息对应的意图类型
            metadata: 扩展元数据

        Returns:
            Message: 添加的消息对象（含数据库 ID）
        """
        now = datetime.now().isoformat()
        meta_json = json.dumps(metadata or {}, ensure_ascii=False)

        db = self._get_db()
        try:
            cursor = db.execute(
                """INSERT INTO messages (conversation_id, role, content, intent, metadata, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (conversation_id, role, content, intent, meta_json, now),
            )
            db.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (now, conversation_id),
            )
            db.commit()

            return Message(
                id=cursor.lastrowid,
                role=role,
                content=content,
                intent=intent,
                metadata=metadata or {},
                created_at=now,
            )
        finally:
            db.close()

    def get_conversation(self, conversation_id: str) -> Optional[Conversation]:
        """获取完整对话（含所有消息）。

        Args:
            conversation_id: 对话 ID

        Returns:
            Conversation 或 None（对话不存在）
        """
        db = self._get_db()
        try:
            # 查询对话
            row = db.execute(
                "SELECT id, title, summary, created_at, updated_at FROM conversations WHERE id = ?",
                (conversation_id,),
            ).fetchone()

            if row is None:
                return None

            # 查询消息
            msg_rows = db.execute(
                "SELECT id, role, content, intent, metadata, created_at "
                "FROM messages WHERE conversation_id = ? ORDER BY id ASC",
                (conversation_id,),
            ).fetchall()

            messages = [
                Message(
                    id=m["id"],
                    role=m["role"],
                    content=m["content"],
                    intent=m["intent"] or "",
                    metadata=json.loads(m["metadata"]) if m["metadata"] else {},
                    created_at=m["created_at"],
                )
                for m in msg_rows
            ]

            return Conversation(
                id=row["id"],
                title=row["title"] or "",
                messages=messages,
                summary=row["summary"] or "",
                created_at=row["created_at"],
                updated_at=row["updated_at"],
            )
        finally:
            db.close()

    def list_conversations(self, limit: int = 20) -> List[ConversationListItem]:
        """列出所有对话（按更新时间倒序）。

        Args:
            limit: 最大返回数量

        Returns:
            ConversationListItem 列表
        """
        db = self._get_db()
        try:
            rows = db.execute(
                """SELECT c.id, c.title, c.summary, c.created_at, c.updated_at,
                          COUNT(m.id) as message_count
                   FROM conversations c
                   LEFT JOIN messages m ON m.conversation_id = c.id
                   GROUP BY c.id
                   ORDER BY c.updated_at DESC
                   LIMIT ?""",
                (limit,),
            ).fetchall()

            return [
                ConversationListItem(
                    id=row["id"],
                    title=row["title"] or "",
                    message_count=row["message_count"],
                    summary=row["summary"] or "",
                    created_at=row["created_at"],
                    updated_at=row["updated_at"],
                )
                for row in rows
            ]
        finally:
            db.close()

    def delete_conversation(self, conversation_id: str) -> bool:
        """删除对话（级联删除所有消息）。

        Args:
            conversation_id: 对话 ID

        Returns:
            bool: 是否成功删除
        """
        db = self._get_db()
        try:
            # 先删消息（虽然外键 CASCADE 会自动删，但显式删除更清晰）
            db.execute("DELETE FROM messages WHERE conversation_id = ?", (conversation_id,))
            cursor = db.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
            db.commit()
            return cursor.rowcount > 0
        finally:
            db.close()

    # ─────────────────────────────────────────────────────────
    # 历史裁剪（Token 感知）
    # ─────────────────────────────────────────────────────────

    def _trim_by_tokens(
        self,
        messages: List[Message],
        max_tokens: int,
    ) -> List[Message]:
        """按 token 预算截断消息列表（保留最新的消息）。

        从最新往最早方向遍历，直到累计 token 数超过预算。

        Args:
            messages: 原始消息列表（已按时间排序）
            max_tokens: token 预算上限

        Returns:
            裁剪后的消息列表（保持时间顺序）
        """
        if not messages:
            return []

        kept: List[Message] = []
        total = 0

        # 从最新往最早遍历（确保保留最近的消息）
        for msg in reversed(messages):
            msg_tokens = self._count_tokens(msg.content) + 4  # +4 为 role 标记
            if total + msg_tokens > max_tokens:
                break
            kept.insert(0, msg)
            total += msg_tokens

        # 确保至少保留最后一对问答（user + assistant）
        if not kept and messages:
            # 找最后一条 user 消息及其后续
            last_user_idx = -1
            for i in range(len(messages) - 1, -1, -1):
                if messages[i].role == "user":
                    last_user_idx = i
                    break
            if last_user_idx >= 0:
                kept = messages[last_user_idx:]

        return kept

    # ─────────────────────────────────────────────────────────
    # 对话历史获取（对外核心 API）
    # ─────────────────────────────────────────────────────────

    def get_history(
        self,
        conversation_id: str,
        max_tokens: Optional[int] = None,
        max_turns: Optional[int] = None,
    ) -> Dict[str, Any]:
        """获取对话历史（自动裁剪 + 摘要）。

        这是给 LLM 调用的核心方法，返回裁剪后的消息列表和摘要。

        Args:
            conversation_id: 对话 ID
            max_tokens: token 预算上限（默认使用配置值）
            max_turns: 最大保留轮次（默认使用配置值）

        Returns:
            dict: {
                "conversation_id": str,
                "summary": str,           # 对话摘要（如果有）
                "messages": list[Message], # 裁剪后的消息
                "total_tokens_estimate": int,
            }
        """
        max_tokens = max_tokens or self.cfg.memory_max_tokens
        max_turns = max_turns or self.cfg.memory_max_turns

        conv = self.get_conversation(conversation_id)
        if conv is None:
            return {
                "conversation_id": conversation_id,
                "summary": "",
                "messages": [],
                "total_tokens_estimate": 0,
            }

        messages = conv.messages

        # 先按轮次限制（1 轮 = user + assistant）
        if max_turns > 0 and len(messages) > max_turns * 2:
            messages = messages[-(max_turns * 2):]

        # 摘要：优先使用已存储的摘要
        summary = conv.summary or ""

        # 如果消息 token 数超预算且有摘要可用，将摘要前置
        total_estimate = self._estimate_total_tokens(messages, summary)
        if total_estimate > max_tokens:
            # 先尝试裁剪消息
            trimmed = self._trim_by_tokens(messages, max_tokens)
            messages = trimmed

        total_estimate = self._estimate_total_tokens(messages, summary)

        return {
            "conversation_id": conversation_id,
            "summary": summary,
            "messages": messages,
            "total_tokens_estimate": total_estimate,
        }

    def build_context(self, conversation_id: str) -> str:
        """构建对话上下文文本（用于注入各能力 prompt）。

        格式：
        ```
        [对话历史摘要]
        用户此前询问了员工手册中的请假规定...
        [最近对话]
        用户: 病假最多几天？
        助手: 根据手册第12页，每年可休15天带薪病假。
        ```

        Args:
            conversation_id: 对话 ID

        Returns:
            str: 格式化的对话上下文文本（可直接注入 prompt）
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

    def needs_summary(self, conversation_id: str) -> bool:
        """判断对话是否需要生成摘要。

        条件：
        1. 摘要功能已启用
        2. 对话消息数超过阈值（max_turns）
        3. 尚未生成摘要 或 有新消息追加后旧摘要过时

        Args:
            conversation_id: 对话 ID

        Returns:
            bool: 是否需要摘要
        """
        if not self.cfg.memory_summary_enabled:
            return False

        conv = self.get_conversation(conversation_id)
        if conv is None:
            return False

        # 消息太少不需要摘要
        if len(conv.messages) <= self.cfg.memory_max_turns:
            return False

        # 没有摘要 → 需要
        if not conv.summary:
            return True

        # 检查是否有"未摘要"的新消息（简单策略：消息数翻倍了）
        # 更精确的做法是记录 last_summarized_message_id
        if len(conv.messages) > self.cfg.memory_max_turns * 3:
            return True

        return False

    # ─────────────────────────────────────────────────────────
    # 摘要生成
    # ─────────────────────────────────────────────────────────

    def _get_summary_llm(self):
        """延迟初始化摘要 LLM（避免在不需要摘要时额外开销）。"""
        if self._summary_llm is None:
            from langchain_community.chat_models import ChatTongyi
            self._summary_llm = ChatTongyi(
                model=self.cfg.memory_summary_model,
                temperature=0,
            )
        return self._summary_llm

    def _generate_summary(self, messages: List[Message]) -> str:
        """调用 LLM 对早期消息生成摘要。

        只摘要前 60% 的消息（保留最近的完整对话）。

        Args:
            messages: 完整消息列表

        Returns:
            str: 生成的摘要文本
        """
        if not messages:
            return ""

        # 取前 60% 的消息生成摘要
        split_idx = max(1, int(len(messages) * 0.6))
        to_summarize = messages[:split_idx]

        # 构造摘要 prompt
        conversation_text = "\n".join([
            f"{'用户' if m.role == 'user' else '助手'}: {m.content}"
            for m in to_summarize
        ])

        max_chars = self.cfg.memory_summary_max_chars
        prompt = f"""请将以下对话历史压缩为一段简洁的摘要（不超过{max_chars}字）。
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
            # LLM 调用失败时，降级为简单截断
            return f"用户与助手进行了{len(to_summarize)}轮对话。"

    def get_or_create_summary(self, conversation_id: str, force: bool = False) -> str:
        """获取或生成对话摘要。

        Args:
            conversation_id: 对话 ID
            force: 是否强制重新生成（忽略已有摘要）

        Returns:
            str: 摘要文本
        """
        if not self.cfg.memory_summary_enabled:
            return ""

        conv = self.get_conversation(conversation_id)
        if conv is None:
            return ""

        # 已有摘要且不强制重新生成
        if conv.summary and not force:
            return conv.summary

        # 消息太少，不需要摘要
        if len(conv.messages) <= 2:
            return ""

        # 生成摘要
        summary = self._generate_summary(conv.messages)

        # 持久化摘要
        if summary:
            db = self._get_db()
            try:
                db.execute(
                    "UPDATE conversations SET summary = ?, updated_at = ? WHERE id = ?",
                    (summary, datetime.now().isoformat(), conversation_id),
                )
                db.commit()
            finally:
                db.close()

        return summary
