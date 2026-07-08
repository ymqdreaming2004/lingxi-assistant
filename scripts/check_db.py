#!/usr/bin/env python
"""检查对话数据库内容"""
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)
db_path = os.path.join(PROJECT_DIR, ".memory", "conversations.db")

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("=" * 80)
print("📊 对话数据库内容")
print("=" * 80)

# 查询对话列表
print("\n💬 对话列表（最近5个）:")
print("-" * 80)
cursor.execute("""
    SELECT id, title, summary, created_at, updated_at 
    FROM conversations 
    ORDER BY updated_at DESC 
    LIMIT 5
""")
conversations = cursor.fetchall()

if not conversations:
    print("  暂无对话记录")
else:
    for idx, conv in enumerate(conversations, 1):
        conv_id, title, summary, created, updated = conv
        print(f"\n{idx}. ID: {conv_id[:8]}...")
        print(f"   标题: {title or '未命名'}")
        print(f"   摘要: {summary[:50] if summary else '无'}...")
        print(f"   创建: {created}")
        print(f"   更新: {updated}")
        
        # 查询该对话的消息数
        cursor.execute(
            "SELECT COUNT(*) FROM messages WHERE conversation_id = ?",
            (conv_id,)
        )
        msg_count = cursor.fetchone()[0]
        print(f"   消息数: {msg_count}")

# 查询总消息数
print("\n" + "-" * 80)
cursor.execute("SELECT COUNT(*) FROM messages")
total_messages = cursor.fetchone()[0]
print(f"\n📈 总消息数: {total_messages}")

# 查询最新消息
print("\n 最近5条消息:")
print("-" * 80)
cursor.execute("""
    SELECT m.role, m.content, m.intent, c.title, m.created_at
    FROM messages m
    JOIN conversations c ON m.conversation_id = c.id
    ORDER BY m.created_at DESC
    LIMIT 5
""")
messages = cursor.fetchall()

for idx, msg in enumerate(messages, 1):
    role, content, intent, title, created = msg
    emoji = "👤" if role == "user" else "🤖"
    print(f"\n{idx}. [{emoji}] {role.upper()} - {title or '未命名'}")
    print(f"   时间: {created}")
    print(f"   意图: {intent or '无'}")
    print(f"   内容: {content[:100]}{'...' if len(content) > 100 else ''}")

print("\n" + "=" * 80)
conn.close()
