"""
config.py — 配置管理模块

职责：
1. 从环境变量/.env 文件加载配置
2. 提供类型安全的配置访问
3. 支持不同环境（开发/测试/生产）

使用方式：
    from config import get_config
    cfg = get_config()
    print(cfg.dashscope_api_key)
"""

import os
from dataclasses import dataclass, field
from typing import List, Optional

# 尝试加载 .env 文件（如果存在）
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv 未安装时跳过


@dataclass
class AppConfig:
    """应用配置类。
    
    所有配置项都有默认值，可以通过环境变量覆盖。
    
    环境变量命名规则：
    - 全大写
    - 下划线分隔
    - 例如：DASHSCOPE_API_KEY, LLM_MODEL, CHROMA_PERSIST_DIR
    """
    
    # ─────────────────────────────────────────────────────────────
    # DashScope API 配置
    # ─────────────────────────────────────────────────────────────
    dashscope_api_key: str = field(
        default_factory=lambda: os.getenv("DASHSCOPE_API_KEY", "")
    )
    
    # ─────────────────────────────────────────────────────────────
    # LLM 模型配置
    # ─────────────────────────────────────────────────────────────
    llm_model: str = field(
        default_factory=lambda: os.getenv("LLM_MODEL", "qwen-max")
    )
    llm_temperature: float = field(
        default_factory=lambda: float(os.getenv("LLM_TEMPERATURE", "0"))
    )
    
    # 意图识别用的模型（轻量级，速度快）
    intent_model: str = field(
        default_factory=lambda: os.getenv("INTENT_MODEL", "qwen-turbo")
    )
    
    # Vision 模型
    vision_model: str = field(
        default_factory=lambda: os.getenv("VISION_MODEL", "qwen-vl-max")
    )
    
    # Embedding 模型
    embedding_model: str = field(
        default_factory=lambda: os.getenv("EMBEDDING_MODEL", "text-embedding-v2")
    )
    
    # ─────────────────────────────────────────────────────────────
    # RAG 配置
    # ─────────────────────────────────────────────────────────────
    chroma_persist_dir: str = field(
        default_factory=lambda: os.getenv("CHROMA_PERSIST_DIR", ".chroma")
    )
    chunk_size: int = field(
        default_factory=lambda: int(os.getenv("CHUNK_SIZE", "800"))
    )
    chunk_overlap: int = field(
        default_factory=lambda: int(os.getenv("CHUNK_OVERLAP", "120"))
    )
    retrieval_k: int = field(
        default_factory=lambda: int(os.getenv("RETRIEVAL_K", "4"))
    )
    
    # ─────────────────────────────────────────────────────────────
    # 记忆模块配置（多轮对话）
    # ─────────────────────────────────────────────────────────────
    memory_max_tokens: int = field(
        default_factory=lambda: int(os.getenv("MEMORY_MAX_TOKENS", "4000"))
    )
    """对话历史注入 prompt 的最大 token 数（含摘要）。"""
    
    memory_max_turns: int = field(
        default_factory=lambda: int(os.getenv("MEMORY_MAX_TURNS", "20"))
    )
    """保留的最近轮次上限（每轮 = user + assistant 各一条）。"""
    
    memory_db_path: str = field(
        default_factory=lambda: os.getenv("MEMORY_DB_PATH", ".memory/conversations.db")
    )
    """SQLite 数据库文件路径。"""
    
    memory_summary_enabled: bool = field(
        default_factory=lambda: os.getenv("MEMORY_SUMMARY_ENABLED", "true").lower() == "true"
    )
    """是否启用对话自动摘要功能。"""
    
    memory_summary_model: str = field(
        default_factory=lambda: os.getenv("MEMORY_SUMMARY_MODEL", "qwen-turbo")
    )
    """生成摘要使用的模型（推荐轻量级，节省成本）。"""
    
    memory_summary_max_chars: int = field(
        default_factory=lambda: int(os.getenv("MEMORY_SUMMARY_MAX_CHARS", "200"))
    )
    """摘要的最大字符数。"""
    
    # ─────────────────────────────────────────────────────────────
    # Agent 配置
    # ─────────────────────────────────────────────────────────────
    agent_recursion_limit: int = field(
        default_factory=lambda: int(os.getenv("AGENT_RECURSION_LIMIT", "25"))
    )
    dangerous_tools: List[str] = field(
        default_factory=lambda: os.getenv(
            "DANGEROUS_TOOLS", 
            "send_email,delete_record,update_config"
        ).split(",")
    )
    
    # ─────────────────────────────────────────────────────────────
    # 意图识别配置
    # ─────────────────────────────────────────────────────────────
    confidence_threshold: float = field(
        default_factory=lambda: float(os.getenv("CONFIDENCE_THRESHOLD", "0.65"))
    )
    
    # ─────────────────────────────────────────────────────────────
    # 服务配置
    # ─────────────────────────────────────────────────────────────
    api_host: str = field(
        default_factory=lambda: os.getenv("API_HOST", "0.0.0.0")
    )
    api_port: int = field(
        default_factory=lambda: int(os.getenv("API_PORT", "8000"))
    )
    
    # 环境标识
    env: str = field(
        default_factory=lambda: os.getenv("ENV", "development")
    )
    
    def __post_init__(self):
        """配置校验。"""
        if not self.dashscope_api_key:
            import warnings
            warnings.warn(
                "DASHSCOPE_API_KEY 未设置，请通过环境变量或 .env 文件配置",
                UserWarning
            )
    
    @property
    def is_production(self) -> bool:
        return self.env == "production"
    
    @property
    def is_development(self) -> bool:
        return self.env == "development"


# 单例模式：全局配置实例
_config: Optional[AppConfig] = None


def get_config() -> AppConfig:
    """获取全局配置实例（单例）。
    
    Returns:
        AppConfig: 配置实例
    """
    global _config
    if _config is None:
        _config = AppConfig()
    return _config


def reload_config() -> AppConfig:
    """重新加载配置（用于测试或热更新）。
    
    Returns:
        AppConfig: 新的配置实例
    """
    global _config
    _config = AppConfig()
    return _config
