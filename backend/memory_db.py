"""
memory_db.py — 对话记忆数据库初始化

使用 Python 内置 sqlite3 模块，零外部依赖。
在 MemoryService 首次实例化时自动调用 init_db()。
"""

import os
import sqlite3
from pathlib import Path


# ─────────────────────────────────────────────────────────────
# SQL DDL
# ─────────────────────────────────────────────────────────────

DDL_CONVERSATIONS = """
CREATE TABLE IF NOT EXISTS conversations (
    id          TEXT PRIMARY KEY,
    title       TEXT DEFAULT '',
    summary     TEXT DEFAULT '',
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);
"""

DDL_MESSAGES = """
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
"""

# 索引：加速按对话 ID 查询消息和时间排序
DDL_INDEXES = [
    "CREATE INDEX IF NOT EXISTS idx_messages_conv_id ON messages(conversation_id);",
    "CREATE INDEX IF NOT EXISTS idx_messages_created ON messages(created_at);",
    "CREATE INDEX IF NOT EXISTS idx_conversations_updated ON conversations(updated_at DESC);",
]

# 启用外键约束
PRAGMA_FOREIGN_KEYS = "PRAGMA foreign_keys = ON;"


# ─────────────────────────────────────────────────────────────
# 初始化函数
# ─────────────────────────────────────────────────────────────

def init_db(db_path: str) -> sqlite3.Connection:
    """初始化数据库，创建表结构。

    幂等操作：使用 IF NOT EXISTS，重复调用不会报错。

    Args:
        db_path: SQLite 数据库文件路径

    Returns:
        sqlite3.Connection: 已初始化的数据库连接
    """
    # 确保目录存在
    db_dir = Path(db_path).parent
    db_dir.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    conn.execute(PRAGMA_FOREIGN_KEYS)

    # 创建表
    conn.execute(DDL_CONVERSATIONS)
    conn.execute(DDL_MESSAGES)

    # 创建索引
    for idx_sql in DDL_INDEXES:
        conn.execute(idx_sql)

    conn.commit()
    return conn


def get_connection(db_path: str) -> sqlite3.Connection:
    """获取数据库连接（每次调用返回新连接）。

    调用方负责关闭连接。

    Args:
        db_path: SQLite 数据库文件路径

    Returns:
        sqlite3.Connection: 数据库连接
    """
    conn = sqlite3.connect(db_path)
    conn.execute(PRAGMA_FOREIGN_KEYS)
    conn.row_factory = sqlite3.Row  # 使查询结果支持按列名访问
    return conn
