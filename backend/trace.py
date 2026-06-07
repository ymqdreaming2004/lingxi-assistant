"""
trace.py — 可观测与全链路 Trace 模块

职责：
1. 为每个请求生成唯一 trace_id
2. 记录各阶段耗时（检索/生成/工具调用）
3. 错误分类（config_error / input_error / timeout / system_error）
4. 支持 tags 分组（生产/测试/灰度）

使用方式：
    trace = Trace("rag_ask", tags=["production"])
    trace.mark("retrieval", True, {"k": 4, "docs_found": 4})
    trace.mark("generation", True, {"answer_chars": 256})
    return {"answer": answer, "trace": trace.dump()}
"""

import time
import uuid
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional


@dataclass
class TraceEvent:
    """单个 Trace 事件。
    
    字段说明：
    - stage: 阶段名称（如 "retrieval", "generation", "tool_call"）
    - ok: 是否成功
    - ms: 从 Trace 开始到此事件的累计耗时（毫秒）
    - duration_ms: 此阶段本身的耗时（毫秒）
    - meta: 关键元数据（如 k 值、文档数、字符数等）
    """
    stage: str
    ok: bool
    ms: int
    duration_ms: int = 0
    meta: Dict[str, Any] = field(default_factory=dict)


class Trace:
    """全链路 Trace 管理器。
    
    设计思想：
    - 每个请求一个 Trace 实例
    - 通过 mark() 记录各阶段
    - 通过 dump() 导出完整 trace 数据
    
    为什么需要 Trace？
    - AI 系统不像传统后端，"请求慢"可能是检索慢、模型生成慢、工具调用超时
    - 没有分阶段 trace，线上排障就是"猜"
    - 有了 trace，可以直接定位到"检索阶段花了 3.2 秒，因为 k=20 太大了"
    """
    
    def __init__(self, name: str, tags: Optional[List[str]] = None):
        """初始化 Trace。
        
        Args:
            name: Trace 名称（如 "rag_ask", "agent_run"）
            tags: 标签列表（如 ["production", "user_123"]）
        """
        self.trace_id = f"t-{uuid.uuid4().hex[:10]}"
        self.name = name
        self.tags = tags or []
        self._t0 = time.time()
        self._last_mark_time = self._t0
        self.events: List[TraceEvent] = []
        self.error: Optional[str] = None
        self.error_kind: Optional[str] = None
    
    def mark(self, stage: str, ok: bool, meta: Optional[Dict[str, Any]] = None) -> "Trace":
        """记录一个阶段事件。
        
        Args:
            stage: 阶段名称
            ok: 是否成功
            meta: 关键元数据
            
        Returns:
            self（支持链式调用）
        """
        now = time.time()
        ms = int((now - self._t0) * 1000)
        duration_ms = int((now - self._last_mark_time) * 1000)
        
        self.events.append(TraceEvent(
            stage=stage,
            ok=ok,
            ms=ms,
            duration_ms=duration_ms,
            meta=meta or {},
        ))
        
        self._last_mark_time = now
        return self
    
    def set_error(self, error: Exception) -> "Trace":
        """设置错误信息。
        
        Args:
            error: 异常对象
            
        Returns:
            self（支持链式调用）
        """
        self.error = str(error)
        self.error_kind = classify_error(error)
        return self
    
    @property
    def total_ms(self) -> int:
        """总耗时（毫秒）。"""
        return int((time.time() - self._t0) * 1000)
    
    @property
    def is_ok(self) -> bool:
        """是否所有阶段都成功。"""
        return all(e.ok for e in self.events) and self.error is None
    
    def dump(self) -> Dict[str, Any]:
        """导出完整 trace 数据。
        
        Returns:
            dict: 包含 trace_id、name、tags、events、total_ms、error 等
        """
        return {
            "trace_id": self.trace_id,
            "name": self.name,
            "tags": self.tags,
            "events": [asdict(e) for e in self.events],
            "total_ms": self.total_ms,
            "ok": self.is_ok,
            "error": self.error,
            "error_kind": self.error_kind,
        }
    
    def __repr__(self) -> str:
        return f"Trace({self.trace_id}, {self.name}, ok={self.is_ok}, total_ms={self.total_ms})"


def classify_error(e: Exception) -> str:
    """错误分类 → 快速定位问题域。
    
    分类规则：
    - config_error: 配置问题（API Key 缺失等）
    - input_error: 输入问题（格式错误等）
    - timeout: 超时
    - rate_limit: 限流
    - system_error: 其他系统错误
    
    Args:
        e: 异常对象
        
    Returns:
        str: 错误分类
    """
    s = str(e).lower()
    
    # 配置错误
    if any(kw in s for kw in ["api_key", "apikey", "unauthorized", "authentication"]):
        return "config_error"
    
    # 超时
    if any(kw in s for kw in ["timeout", "timed out", "deadline"]):
        return "timeout"
    
    # 限流
    if any(kw in s for kw in ["rate limit", "ratelimit", "too many requests", "429"]):
        return "rate_limit"
    
    # 输入错误
    if any(kw in s for kw in ["format", "invalid", "parse", "json", "validation"]):
        return "input_error"
    
    # 其他
    return "system_error"


# ─────────────────────────────────────────────────────────────
# 便捷函数
# ─────────────────────────────────────────────────────────────

def create_trace(name: str, tags: Optional[List[str]] = None) -> Trace:
    """创建新的 Trace 实例。
    
    Args:
        name: Trace 名称
        tags: 标签列表
        
    Returns:
        Trace: 新的 Trace 实例
    """
    return Trace(name, tags)
