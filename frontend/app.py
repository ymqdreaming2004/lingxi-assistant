import io
import json
import os
from datetime import datetime
from typing import Dict, List, Optional

import pandas as pd
import streamlit as st
import requests

# 后端 API 基础地址
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")


# ═════════════════════════════════════════════════════════════
# 会话状态初始化
# ═════════════════════════════════════════════════════════════

def init_session_state():
    """初始化 Streamlit 会话状态。"""
    if "conversation_id" not in st.session_state:
        st.session_state.conversation_id = None
    if "conversations" not in st.session_state:
        st.session_state.conversations = []
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "api_base" not in st.session_state:
        st.session_state.api_base = API_BASE_URL


def load_conversations():
    """从后端加载对话列表。"""
    try:
        resp = requests.get(
            f"{st.session_state.api_base}/conversations?limit=30",
            timeout=5,
        )
        if resp.status_code == 200:
            st.session_state.conversations = resp.json().get("conversations", [])
        else:
            st.session_state.conversations = []
    except Exception:
        st.session_state.conversations = []


def load_messages(conversation_id: str):
    """从后端加载指定对话的消息。"""
    try:
        resp = requests.get(
            f"{st.session_state.api_base}/conversation/{conversation_id}",
            timeout=5,
        )
        if resp.status_code == 200:
            data = resp.json()
            st.session_state.messages = data.get("messages", [])
        else:
            st.session_state.messages = []
    except Exception:
        st.session_state.messages = []


def create_conversation(title: str = "") -> Optional[str]:
    """创建新对话，返回 conversation_id。"""
    try:
        resp = requests.post(
            f"{st.session_state.api_base}/conversation/create",
            json={"title": title or "新对话"},
            timeout=5,
        )
        if resp.status_code == 200:
            data = resp.json()
            return data.get("conversation_id")
    except Exception:
        pass
    return None


def delete_conversation_api(conversation_id: str) -> bool:
    """删除对话。"""
    try:
        resp = requests.delete(
            f"{st.session_state.api_base}/conversation/{conversation_id}",
            timeout=5,
        )
        return resp.status_code == 200
    except Exception:
        return False


def send_chat(question: str, conversation_id: Optional[str] = None) -> Optional[dict]:
    """发送消息到 /chat 统一端点。"""
    try:
        resp = requests.post(
            f"{st.session_state.api_base}/chat",
            json={
                "conversation_id": conversation_id,
                "question": question,
                "tags": [],
            },
            timeout=60,
        )
        if resp.status_code == 200:
            return resp.json()
    except Exception as e:
        st.error(f"请求失败: {e}")
    return None


# ═════════════════════════════════════════════════════════════
# UI 组件
# ═════════════════════════════════════════════════════════════

def render_sidebar():
    """渲染侧边栏：配置 + 对话列表 + 能力面板。"""
    with st.sidebar:
        st.header("⚙️ 配置")
        api_base = st.text_input(
            "Backend API URL",
            value=st.session_state.api_base,
            key="api_base_input",
        )
        if api_base != st.session_state.api_base:
            st.session_state.api_base = api_base

        st.divider()

        # ── 对话管理 ──
        st.header("💬 对话列表")

        # 新建对话按钮
        if st.button("➕ 新建对话", use_container_width=True, type="primary"):
            conv_id = create_conversation()
            if conv_id:
                st.session_state.conversation_id = conv_id
                st.session_state.messages = []
                load_conversations()
                st.rerun()

        # 刷新按钮
        if st.button("🔄 刷新列表", use_container_width=True):
            load_conversations()
            st.rerun()

        # 对话列表
        conversations = st.session_state.get("conversations", [])
        if not conversations:
            st.caption("暂无对话，点击上方按钮创建")

        for conv in conversations:
            conv_id = conv.get("id", "")
            title = conv.get("title", "未命名") or "未命名"
            msg_count = conv.get("message_count", 0)
            updated = conv.get("updated_at", "")[:16] if conv.get("updated_at") else ""

            # 高亮当前对话
            is_active = conv_id == st.session_state.get("conversation_id")

            col1, col2 = st.columns([4, 1])
            with col1:
                btn_label = f"{'🔵 ' if is_active else ''}{title} ({msg_count}条)"
                if st.button(
                    btn_label,
                    key=f"conv_{conv_id}",
                    use_container_width=True,
                    type="secondary" if not is_active else "primary",
                ):
                    st.session_state.conversation_id = conv_id
                    load_messages(conv_id)
                    st.rerun()
            with col2:
                if st.button("🗑️", key=f"del_{conv_id}", help="删除此对话"):
                    if delete_conversation_api(conv_id):
                        if st.session_state.conversation_id == conv_id:
                            st.session_state.conversation_id = None
                            st.session_state.messages = []
                        load_conversations()
                        st.rerun()

        st.divider()

        # ── 文件上传面板 ──
        st.header("📁 文件上传")

        uploaded_csv = st.file_uploader("📊 CSV（数据分析）", type=["csv"], key="csv_uploader")
        uploaded_pdf = st.file_uploader("📄 PDF（RAG 问答）", type=["pdf"], key="pdf_uploader")
        uploaded_img = st.file_uploader("🖼️ 图片（Vision）", type=["png", "jpg", "jpeg", "webp"], key="img_uploader")

        # 存储上传的文件到 session_state
        if uploaded_csv:
            st.session_state.csv_file = uploaded_csv
        if uploaded_pdf:
            st.session_state.pdf_file = uploaded_pdf
        if uploaded_img:
            st.session_state.img_file = uploaded_img

        # 显示已上传文件状态
        has_file = False
        for label, key in [("📊 CSV", "csv_file"), ("📄 PDF", "pdf_file"), ("🖼️ 图片", "img_file")]:
            if key in st.session_state and st.session_state[key] is not None:
                st.success(f"{label}: {st.session_state[key].name}")
                has_file = True
        if not has_file:
            st.caption("暂未上传文件")


def render_chat_area():
    """渲染对话区域。"""
    # 意图徽章
    badge_map = {
        "rag_qa": "📄 RAG",
        "data_agent": "📊 数据分析",
        "vision_extract": "🖼️ Vision",
        "general": "💬 问答",
        "error": "❌ 错误",
    }

    for msg in st.session_state.messages:
        role = msg.get("role", "user")
        content = msg.get("content", "")
        intent = msg.get("intent", "")

        with st.chat_message(role):
            if role == "assistant" and intent and intent != "error":
                intent_badges = [badge_map.get(i, i) for i in intent.split(",")]
                st.caption(f"路由: {', '.join(intent_badges)}")
            st.markdown(content)


def handle_user_input(prompt: str):
    """处理用户输入。"""
    current_conv_id = st.session_state.get("conversation_id")

    # 1. 添加用户消息到本地显示
    st.session_state.messages.append({
        "role": "user",
        "content": prompt,
        "intent": "",
        "created_at": datetime.now().isoformat(),
    })

    # 2. 检查是否有文件需要走特定端点
    intent_result = _recognize_intent(prompt)

    has_csv = "csv_file" in st.session_state and st.session_state.csv_file is not None
    has_pdf = "pdf_file" in st.session_state and st.session_state.pdf_file is not None
    has_img = "img_file" in st.session_state and st.session_state.img_file is not None

    intents = intent_result.get("intent", [])

    # 3. 如果匹配到需要文件的意图且文件已上传，走专用端点
    answer = None
    if "data_agent" in intents and has_csv:
        answer = _call_agent(prompt, current_conv_id)
    elif "rag_qa" in intents and has_pdf:
        answer = _call_rag(prompt, current_conv_id)
    elif "vision_extract" in intents and has_img:
        answer = _call_vision(prompt, current_conv_id)
    elif has_img and ("图片" in prompt or "图" in prompt or "照片" in prompt or "截图" in prompt):
        # 兜底逻辑：如果用户已上传图片且问题包含图片相关词汇，强制走 Vision
        print(f"⚠️ 意图识别可能失败，但检测到图片和图片相关问题，强制走 Vision 端点")
        answer = _call_vision(prompt, current_conv_id)
    else:
        # 走统一 /chat 端点
        result = send_chat(prompt, current_conv_id)
        if result:
            if not current_conv_id:
                st.session_state.conversation_id = result.get("conversation_id")
            answer = result.get("answer", "")

    if answer:
        st.session_state.messages.append({
            "role": "assistant",
            "content": answer,
            "intent": ",".join(intents) if intents else "general",
            "created_at": datetime.now().isoformat(),
        })

    # 4. 刷新对话列表
    load_conversations()


def _recognize_intent(prompt: str) -> dict:
    """调用意图识别 API。"""
    try:
        resp = requests.post(
            f"{st.session_state.api_base}/intent/recognize",
            json={"question": prompt},
            timeout=10,
        )
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        pass
    return {"intent": ["general"], "confidence": 0.5, "slots": {}}


def _call_rag(prompt: str, conv_id: Optional[str]) -> Optional[str]:
    """调用 RAG 端点（带文件）。"""
    try:
        pdf = st.session_state.pdf_file
        files = {"file": (pdf.name, pdf.getvalue(), "application/pdf")}
        data = {"question": prompt}
        if conv_id:
            data["conversation_id"] = conv_id
        resp = requests.post(
            f"{st.session_state.api_base}/rag/ask_with_pdf",
            files=files,
            data=data,
            timeout=30,
        )
        if resp.status_code == 200:
            result = resp.json()
            answer = f"📄 **RAG 回答**:\n{result['answer']}\n\n"
            if result.get("citations"):
                citations = result["citations"][:3]
                answer += "📚 **引用来源**:\n"
                for c in citations:
                    answer += f"- 第{c.get('page', '?')}页: {c.get('content', '')[:50]}...\n"
            if not conv_id and result.get("conversation_id"):
                st.session_state.conversation_id = result["conversation_id"]
            return answer
    except Exception as e:
        return f"❌ RAG 请求失败: {e}"
    return None


def _call_agent(prompt: str, conv_id: Optional[str]) -> Optional[str]:
    """调用 Agent 端点（带文件）。"""
    try:
        csv = st.session_state.csv_file
        df = pd.read_csv(io.BytesIO(csv.getvalue()))

        files = {"file": (csv.name, csv.getvalue(), "text/csv")}
        data = {"question": prompt}
        if conv_id:
            data["conversation_id"] = conv_id

        resp = requests.post(
            f"{st.session_state.api_base}/agent/analyze",
            files=files,
            data=data,
            timeout=60,
        )
        if resp.status_code == 200:
            result = resp.json()
            answer = f"📊 **数据分析结果**:\n```\n{result['answer']}\n```\n"
            answer += f"\n📝 **生成代码**:\n```python\n{result['code']}\n```\n"
            if result.get("chart"):
                answer += "\n📈 图表已生成"
            if not conv_id and result.get("conversation_id"):
                st.session_state.conversation_id = result["conversation_id"]
            return answer
    except Exception as e:
        return f"❌ Agent 请求失败: {e}"
    return None


def _call_vision(prompt: str, conv_id: Optional[str]) -> Optional[str]:
    """调用 Vision 端点（带文件）。"""
    try:
        img = st.session_state.img_file
        files = {"file": (img.name, img.getvalue(), img.type)}
        data = {"question": prompt}
        if conv_id:
            data["conversation_id"] = conv_id

        resp = requests.post(
            f"{st.session_state.api_base}/vision/extract",
            files=files,
            data=data,
            timeout=30,
        )
        if resp.status_code == 200:
            result = resp.json()
            answer = f"🖼️ **识别结果**:\n{result['answer']}\n\n"
            if result.get("contract"):
                answer += f"📋 **结构化数据**:\n```json\n{json.dumps(result['contract'], ensure_ascii=False, indent=2)}\n```\n"
            if not conv_id and result.get("conversation_id"):
                st.session_state.conversation_id = result["conversation_id"]
            return answer
    except Exception as e:
        return f"❌ Vision 请求失败: {e}"
    return None


# ═════════════════════════════════════════════════════════════
# 主入口
# ═════════════════════════════════════════════════════════════

def main():
    """Streamlit 主入口。"""

    st.set_page_config(
        page_title="Enterprise AI Copilot",
        page_icon="🤖",
        layout="wide",
    )

    init_session_state()

    # 页面加载时刷新对话列表
    if not st.session_state.conversations:
        load_conversations()

    # 侧边栏
    render_sidebar()

    # 主区域
    st.title("🤖 Enterprise AI Copilot")
    st.caption("智能对话助手 | 多轮对话 · RAG · Agent · Vision | v2.0 记忆增强")

    # 当前对话状态
    conv_id = st.session_state.get("conversation_id")
    if conv_id:
        conv_info = next(
            (c for c in st.session_state.conversations if c.get("id") == conv_id),
            None,
        )
        title = conv_info.get("title", "对话") if conv_info else "对话"
        msg_count = conv_info.get("message_count", 0) if conv_info else 0
        st.caption(f"📌 当前对话: **{title}** ({msg_count} 条消息)")
    else:
        st.info("👈 从左侧创建或选择一个对话开始")

    # 渲染对话历史
    render_chat_area()

    # 聊天输入框
    prompt = st.chat_input("发送消息...")

    if prompt:
        handle_user_input(prompt)
        st.rerun()


if __name__ == "__main__":
    main()
