"""
api_server.py — FastAPI 后端服务

职责：
1. 把 RAG / Agent / Vision / Memory 能力收敛成 RESTful API
2. 统一的请求/响应格式
3. 全链路 Trace 支持
4. 多轮对话记忆管理（v2.0）

启动方式：
    uvicorn api_server:app --port 8000 --reload

API 列表：
    # 记忆管理（v2.0 新增）
    POST   /conversation/create              - 创建新对话
    GET    /conversation/{id}                 - 获取对话详情
    GET    /conversation/{id}/history         - 获取对话历史（给LLM用）
    POST   /conversation/{id}/summarize       - 生成/刷新摘要
    GET    /conversations                     - 列举所有对话
    DELETE /conversation/{id}                 - 删除对话
    POST   /chat                              - 统一对话入口（意图识别+路由+记忆）

    # 原子能力
    POST /intent/recognize  - 意图识别
    POST /rag/ingest        - 导入 PDF 到向量库
    POST /rag/ask           - RAG 问答
    POST /agent/analyze     - 数据分析
    POST /vision/extract    - 图片信息提取
    GET  /health            - 健康检查
"""

import os
import tempfile
from typing import List, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.config import get_config
from backend.trace import Trace
from backend.services import IntentService, RagService, AgentService, VisionService, MemoryService
from backend.models import (
    ChatRequest,
    ChatResponse,
    ConversationCreateRequest,
    ConversationCreateResponse,
    ConversationHistoryResponse,
    ConversationListItem,
)


# ─────────────────────────────────────────────────────────────
# FastAPI 应用初始化
# ─────────────────────────────────────────────────────────────

app = FastAPI(
    title="Enterprise AI Copilot",
    description="企业级 AI 助手 API - 整合 RAG / Agent / Vision / Memory 能力",
    version="2.0.0",
)

# CORS 配置（允许前端跨域调用）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─────────────────────────────────────────────────────────────
# 服务实例（延迟初始化）
# ─────────────────────────────────────────────────────────────

_intent_service: Optional[IntentService] = None
_rag_service: Optional[RagService] = None
_agent_service: Optional[AgentService] = None
_vision_service: Optional[VisionService] = None
_memory_service: Optional[MemoryService] = None


def get_intent_service() -> IntentService:
    global _intent_service
    if _intent_service is None:
        _intent_service = IntentService()
    return _intent_service


def get_rag_service() -> RagService:
    global _rag_service
    if _rag_service is None:
        _rag_service = RagService()
    return _rag_service


def get_agent_service() -> AgentService:
    global _agent_service
    if _agent_service is None:
        _agent_service = AgentService()
    return _agent_service


def get_vision_service() -> VisionService:
    global _vision_service
    if _vision_service is None:
        _vision_service = VisionService()
    return _vision_service


def get_memory_service() -> MemoryService:
    global _memory_service
    if _memory_service is None:
        _memory_service = MemoryService()
    return _memory_service


# ─────────────────────────────────────────────────────────────
# 请求/响应模型（原有原子能力）
# ─────────────────────────────────────────────────────────────

class IntentRequest(BaseModel):
    question: str
    conversation_id: Optional[str] = None
    tags: List[str] = []


class IntentResponse(BaseModel):
    intent: List[str]
    slots: dict
    confidence: float
    route_description: str
    trace: dict


class RagAskRequest(BaseModel):
    question: str
    collection: str = "default"
    k: int = 4
    conversation_id: Optional[str] = None
    tags: List[str] = []


class RagAskResponse(BaseModel):
    answer: str
    citations: list
    trace: dict


class AgentAnalyzeRequest(BaseModel):
    question: str
    conversation_id: Optional[str] = None
    tags: List[str] = []


class AgentAnalyzeResponse(BaseModel):
    answer: str
    code: str
    chart: Optional[str] = None
    trace: dict


class VisionExtractRequest(BaseModel):
    question: str
    conversation_id: Optional[str] = None
    tags: List[str] = []


class VisionExtractResponse(BaseModel):
    answer: str
    contract: dict
    trace: dict


class HealthResponse(BaseModel):
    status: str
    env: str
    api_key_configured: bool


# ─────────────────────────────────────────────────────────────
# 辅助函数
# ─────────────────────────────────────────────────────────────

def _get_conversation_context(conversation_id: Optional[str]) -> str:
    """获取对话上下文文本（如果提供了 conversation_id）。
    
    Args:
        conversation_id: 对话 ID（可为 None）
        
    Returns:
        str: 格式化的对话上下文（无对话时返回空字符串）
    """
    if not conversation_id:
        return ""
    try:
        memory = get_memory_service()
        return memory.build_context(conversation_id)
    except Exception:
        return ""


def _maybe_summarize(conversation_id: Optional[str]):
    """如果对话需要摘要，自动触发生成。
    
    Args:
        conversation_id: 对话 ID（可为 None）
    """
    if not conversation_id:
        return
    try:
        memory = get_memory_service()
        if memory.needs_summary(conversation_id):
            memory.get_or_create_summary(conversation_id)
    except Exception:
        pass  # 摘要失败不影响主流程


# ─────────────────────────────────────────────────────────────
# API 端点 — 健康检查
# ─────────────────────────────────────────────────────────────

@app.get("/health", response_model=HealthResponse)
def health_check():
    """健康检查。"""
    cfg = get_config()
    return HealthResponse(
        status="ok",
        env=cfg.env,
        api_key_configured=bool(cfg.dashscope_api_key),
    )


# ═════════════════════════════════════════════════════════════
# API 端点 — 对话记忆管理（v2.0 新增）
# ═════════════════════════════════════════════════════════════

@app.post("/conversation/create", response_model=ConversationCreateResponse)
def create_conversation(req: ConversationCreateRequest):
    """创建新对话。

    返回 conversation_id，前端凭此 ID 进行后续多轮交互。
    """
    try:
        memory = get_memory_service()
        conv_id = memory.create_conversation(title=req.title)

        conv = memory.get_conversation(conv_id)
        return ConversationCreateResponse(
            conversation_id=conv_id,
            title=conv.title if conv else "",
            created_at=conv.created_at if conv else "",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/conversation/{conversation_id}")
def get_conversation(conversation_id: str):
    """获取完整对话（含所有消息）。"""
    memory = get_memory_service()
    conv = memory.get_conversation(conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail=f"对话不存在: {conversation_id}")
    return conv.model_dump()


@app.get("/conversation/{conversation_id}/history", response_model=ConversationHistoryResponse)
def get_conversation_history(
    conversation_id: str,
    max_tokens: Optional[int] = None,
    max_turns: Optional[int] = None,
):
    """获取对话历史——给 LLM 用的裁剪版。

    自动应用 Token 感知裁剪和对话摘要。
    """
    memory = get_memory_service()
    conv = memory.get_conversation(conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail=f"对话不存在: {conversation_id}")

    history = memory.get_history(conversation_id, max_tokens, max_turns)
    return ConversationHistoryResponse(
        conversation_id=conversation_id,
        summary=history["summary"],
        messages=history["messages"],
        total_tokens_estimate=history["total_tokens_estimate"],
    )


@app.post("/conversation/{conversation_id}/summarize")
def summarize_conversation(conversation_id: str, force: bool = False):
    """手动触发对话摘要生成。
    
    Args:
        conversation_id: 对话 ID
        force: 是否强制重新生成（默认复用已有摘要）
    """
    memory = get_memory_service()
    conv = memory.get_conversation(conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail=f"对话不存在: {conversation_id}")

    summary = memory.get_or_create_summary(conversation_id, force=force)
    return {
        "conversation_id": conversation_id,
        "summary": summary,
        "message_count": len(conv.messages),
    }


@app.get("/conversations")
def list_conversations(limit: int = 20):
    """列举所有对话（按更新时间倒序）。"""
    memory = get_memory_service()
    items = memory.list_conversations(limit=limit)
    return {"conversations": [item.model_dump() for item in items]}


@app.delete("/conversation/{conversation_id}")
def delete_conversation(conversation_id: str):
    """删除对话及其所有消息。"""
    memory = get_memory_service()
    deleted = memory.delete_conversation(conversation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"对话不存在: {conversation_id}")
    return {"conversation_id": conversation_id, "deleted": True}


# ═════════════════════════════════════════════════════════════
# API 端点 — 统一对话入口（v2.0 新增，核心端点）
# ═════════════════════════════════════════════════════════════

@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    """统一对话入口。

    流程：
    1. 无 conversation_id → 自动创建新对话
    2. 添加用户消息到对话历史
    3. 意图识别
    4. 构建对话上下文（摘要 + 最近历史）
    5. 路由到对应能力（RAG / Agent / Vision / General）
    6. 添加助手回复到对话历史
    7. 检查是否需要自动摘要
    8. 返回统一响应
    """
    trace = Trace("chat", tags=req.tags)
    memory = get_memory_service()

    # ── Step 1: 确保对话存在 ──
    conversation_id = req.conversation_id
    if not conversation_id:
        conversation_id = memory.create_conversation()
        trace.mark("create_conv", True, {"conversation_id": conversation_id})

    # ── Step 2: 添加用户消息 ──
    memory.add_message(conversation_id, "user", req.question)
    trace.mark("add_user_msg", True, {})

    # ── Step 3: 意图识别 ──
    try:
        intent_service = get_intent_service()
        intent_result = intent_service.recognize(req.question)

        trace.mark("intent_recognize", True, {
            "intent": intent_result.intent,
            "confidence": intent_result.confidence,
        })
    except Exception as e:
        trace.set_error(e)
        memory.add_message(
            conversation_id, "assistant",
            f"意图识别失败: {e}",
            intent="error",
        )
        return ChatResponse(
            conversation_id=conversation_id,
            answer=f"❌ 意图识别失败: {e}",
            trace=trace.dump(),
        )

    # ── Step 4: 构建对话上下文 ──
    conversation_context = _get_conversation_context(conversation_id)
    if conversation_context:
        trace.mark("build_context", True, {"context_chars": len(conversation_context)})

    # ── Step 5-6: 路由 + 生成回复 ──
    answer_parts = []
    citations_all = []
    code_all = ""
    chart_all = None
    contract_all = {}

    # 意图徽章
    badge_map = {
        "rag_qa": "📄 RAG",
        "data_agent": "📊 数据分析",
        "vision_extract": "🖼️ Vision",
        "general": "💬 普通问答",
    }
    intent_badges = [badge_map.get(i, i) for i in intent_result.intent]
    answer_parts.append(
        f"🎯 **意图识别**: {', '.join(intent_badges)} "
        f"(置信度: {intent_result.confidence:.0%})"
    )

    for intent in intent_result.intent:
        if intent == "rag_qa":
            rag_service = get_rag_service()
            try:
                result = rag_service.ask(
                    req.question,
                    conversation_context=conversation_context,
                    trace=trace,
                )
                answer_parts.append(f"📄 **RAG 回答**:\n{result['answer']}")
                citations_all.extend(result.get("citations", []))
                trace.mark("rag_ask", True, {"citations": len(citations_all)})
            except Exception as e:
                answer_parts.append(f"⚠️ RAG 问答失败: {e}")
                trace.mark("rag_ask", False, {"error": str(e)})

        elif intent == "data_agent":
            answer_parts.append("⚠️ 数据分析需要通过 /agent/analyze 端点上传 CSV 文件")

        elif intent == "vision_extract":
            answer_parts.append("⚠️ 图片识别需要通过 /vision/extract 端点上传图片")

        else:  # general
            try:
                from langchain_community.chat_models import ChatTongyi
                from langchain_core.messages import AIMessage, HumanMessage

                llm = ChatTongyi(
                    model=get_config().llm_model,
                    temperature=0.7,
                )

                # 构造带历史的 prompt
                history = memory.get_history(conversation_id)
                messages = []

                # 注入摘要为 system message
                if history["summary"]:
                    messages.append(HumanMessage(
                        content=f"[对话历史摘要，供参考]\n{history['summary']}"
                    ))

                for msg in history["messages"][:-1]:  # 排除刚添加的用户消息
                    if msg.role == "user":
                        messages.append(HumanMessage(content=msg.content))
                    elif msg.role == "assistant":
                        messages.append(AIMessage(content=msg.content))

                messages.append(HumanMessage(content=req.question))

                resp = llm.invoke(messages)
                answer = resp.content if isinstance(resp.content, str) else str(resp.content)

                answer_parts.append(f"💬 **回答**:\n{answer}")
                trace.mark("general_answer", True, {"answer_chars": len(answer)})
            except Exception as e:
                answer_parts.append(f"❌ 普通问答失败: {e}")
                trace.mark("general_answer", False, {"error": str(e)})

    full_answer = "\n\n".join(answer_parts)

    # ── Step 6: 添加助手回复 ──
    memory.add_message(
        conversation_id, "assistant",
        full_answer,
        intent=",".join(intent_result.intent),
    )
    trace.mark("add_assistant_msg", True, {})

    # ── Step 7: 检查自动摘要 ──
    _maybe_summarize(conversation_id)

    return ChatResponse(
        conversation_id=conversation_id,
        intent=intent_result.intent,
        confidence=intent_result.confidence,
        route_description=intent_service.route_description(intent_result),
        answer=full_answer,
        citations=citations_all,
        code=code_all,
        chart=chart_all,
        contract=contract_all,
        trace=trace.dump(),
    )


# ═════════════════════════════════════════════════════════════
# API 端点 — 原子能力（保持向下兼容，新增 conversation_id）
# ═════════════════════════════════════════════════════════════

@app.post("/intent/recognize", response_model=IntentResponse)
def recognize_intent(req: IntentRequest):
    """意图识别。

    将用户自然语言输入解析为结构化 JSON（intent/slots/confidence）。
    支持可选 conversation_id，结果同时存入对话。
    """
    trace = Trace("intent_recognize", tags=req.tags)

    try:
        service = get_intent_service()
        result = service.recognize(req.question)

        trace.mark("recognize", True, {
            "intent": result.intent,
            "confidence": result.confidence,
        })

        # 如果提供了 conversation_id，记录意图到对话
        if req.conversation_id:
            try:
                memory = get_memory_service()
                memory.add_message(
                    req.conversation_id, "user", req.question,
                    intent=",".join(result.intent),
                )
            except Exception:
                pass  # 记录失败不影响主流程

        return IntentResponse(
            intent=result.intent,
            slots=result.slots.model_dump(),
            confidence=result.confidence,
            route_description=service.route_description(result),
            trace=trace.dump(),
        )
    except Exception as e:
        trace.set_error(e)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/rag/ingest")
async def rag_ingest(
    file: UploadFile = File(...),
    collection: str = Form("default"),
    tags: str = Form(""),
):
    """导入 PDF 到向量库。"""
    tag_list = [t.strip() for t in tags.split(",") if t.strip()]
    trace = Trace("rag_ingest", tags=tag_list)

    try:
        content = await file.read()
        service = get_rag_service()
        result = service.ingest(content, collection, trace)

        return {
            "chunks": result["chunks"],
            "collection": result["collection"],
            "trace": trace.dump(),
        }
    except Exception as e:
        trace.set_error(e)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/rag/ask", response_model=RagAskResponse)
def rag_ask(req: RagAskRequest):
    """RAG 问答。

    从向量库检索相关文档，生成带引用的答案。
    支持可选 conversation_id，注入对话上下文。
    """
    trace = Trace("rag_ask", tags=req.tags)

    try:
        service = get_rag_service()
        conversation_context = _get_conversation_context(req.conversation_id)
        result = service.ask(
            req.question, req.collection, req.k,
            conversation_context=conversation_context,
            trace=trace,
        )

        # 如果提供了 conversation_id，记录问答到对话
        if req.conversation_id:
            try:
                memory = get_memory_service()
                memory.add_message(req.conversation_id, "user", req.question, intent="rag_qa")
                memory.add_message(
                    req.conversation_id, "assistant",
                    result["answer"], intent="rag_qa",
                )
                _maybe_summarize(req.conversation_id)
            except Exception:
                pass

        return RagAskResponse(
            answer=result["answer"],
            citations=result["citations"],
            trace=trace.dump(),
        )
    except Exception as e:
        trace.set_error(e)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/rag/ask_with_pdf")
async def rag_ask_with_pdf(
    file: UploadFile = File(...),
    question: str = Form(...),
    conversation_id: Optional[str] = Form(None),
    tags: str = Form(""),
):
    """一次性 RAG：上传 PDF + 提问（不持久化）。

    支持可选 conversation_id，注入对话上下文。
    """
    tag_list = [t.strip() for t in tags.split(",") if t.strip()]
    trace = Trace("rag_ask_with_pdf", tags=tag_list)

    try:
        content = await file.read()
        service = get_rag_service()
        conversation_context = _get_conversation_context(conversation_id)
        result = service.ask_with_pdf(
            question, content,
            conversation_context=conversation_context,
            trace=trace,
        )

        # 如果提供了 conversation_id，记录问答到对话
        if conversation_id:
            try:
                memory = get_memory_service()
                memory.add_message(conversation_id, "user", question, intent="rag_qa")
                memory.add_message(conversation_id, "assistant", result["answer"], intent="rag_qa")
                _maybe_summarize(conversation_id)
            except Exception:
                pass

        return {
            "answer": result["answer"],
            "citations": result["citations"],
            "trace": trace.dump(),
        }
    except Exception as e:
        trace.set_error(e)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/agent/analyze")
async def agent_analyze(
    file: UploadFile = File(...),
    question: str = Form(...),
    conversation_id: Optional[str] = Form(None),
    tags: str = Form(""),
):
    """数据分析。

    上传 CSV，用自然语言提问，返回分析结果和生成的代码。
    支持可选 conversation_id，注入对话上下文。
    """
    tag_list = [t.strip() for t in tags.split(",") if t.strip()]
    trace = Trace("agent_analyze", tags=tag_list)

    try:
        content = await file.read()
        service = get_agent_service()
        conversation_context = _get_conversation_context(conversation_id)
        result = service.analyze_csv(
            content, question,
            conversation_context=conversation_context,
            trace=trace,
        )

        # 如果提供了 conversation_id，记录问答到对话
        if conversation_id:
            try:
                memory = get_memory_service()
                memory.add_message(conversation_id, "user", question, intent="data_agent")
                memory.add_message(conversation_id, "assistant", result["answer"], intent="data_agent")
                _maybe_summarize(conversation_id)
            except Exception:
                pass

        return {
            "answer": result["answer"],
            "code": result["code"],
            "chart": result["chart"],
            "trace": trace.dump(),
        }
    except Exception as e:
        trace.set_error(e)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/vision/extract")
async def vision_extract(
    file: UploadFile = File(...),
    question: str = Form(...),
    conversation_id: Optional[str] = Form(None),
    tags: str = Form(""),
):
    """图片信息提取。

    上传图片，用自然语言提问，返回结构化 JSON 和答案。
    支持可选 conversation_id，注入对话上下文。
    """
    tag_list = [t.strip() for t in tags.split(",") if t.strip()]
    trace = Trace("vision_extract", tags=tag_list)

    try:
        content = await file.read()

        # 保存到临时文件
        with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmp:
            tmp.write(content)
            tmp_path = tmp.name

        try:
            service = get_vision_service()
            conversation_context = _get_conversation_context(conversation_id)
            result = service.extract(
                tmp_path, question,
                conversation_context=conversation_context,
                trace=trace,
            )

            # 如果提供了 conversation_id，记录问答到对话
            if conversation_id:
                try:
                    memory = get_memory_service()
                    memory.add_message(conversation_id, "user", question, intent="vision_extract")
                    memory.add_message(conversation_id, "assistant", result["answer"], intent="vision_extract")
                    _maybe_summarize(conversation_id)
                except Exception:
                    pass

            return {
                "answer": result["answer"],
                "contract": result["contract"],
                "trace": trace.dump(),
            }
        finally:
            os.unlink(tmp_path)
    except Exception as e:
        trace.set_error(e)
        raise HTTPException(status_code=500, detail=str(e))


# ─────────────────────────────────────────────────────────────
# 主入口
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    cfg = get_config()
    uvicorn.run(app, host=cfg.api_host, port=cfg.api_port)
