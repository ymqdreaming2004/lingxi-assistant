"""
api_server.py — FastAPI 后端服务

职责：
1. 把 RAG / Agent / Vision 能力收敛成 RESTful API
2. 统一的请求/响应格式
3. 全链路 Trace 支持

启动方式：
    uvicorn api_server:app --port 8000 --reload

API 列表：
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

from config import get_config
from trace import Trace
from services import IntentService, RagService, AgentService, VisionService


# ─────────────────────────────────────────────────────────────
# FastAPI 应用初始化
# ─────────────────────────────────────────────────────────────

app = FastAPI(
    title="Enterprise AI Copilot",
    description="企业级 AI 助手 API - 整合 RAG / Agent / Vision 能力",
    version="1.0.0",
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


# ─────────────────────────────────────────────────────────────
# 请求/响应模型
# ─────────────────────────────────────────────────────────────

class IntentRequest(BaseModel):
    question: str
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
    tags: List[str] = []


class RagAskResponse(BaseModel):
    answer: str
    citations: list
    trace: dict


class AgentAnalyzeRequest(BaseModel):
    question: str
    tags: List[str] = []


class AgentAnalyzeResponse(BaseModel):
    answer: str
    code: str
    chart: Optional[str] = None
    trace: dict


class VisionExtractRequest(BaseModel):
    question: str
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
# API 端点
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


@app.post("/intent/recognize", response_model=IntentResponse)
def recognize_intent(req: IntentRequest):
    """意图识别。
    
    将用户自然语言输入解析为结构化 JSON（intent/slots/confidence）。
    """
    trace = Trace("intent_recognize", tags=req.tags)
    
    try:
        service = get_intent_service()
        result = service.recognize(req.question)
        
        trace.mark("recognize", True, {
            "intent": result.intent,
            "confidence": result.confidence,
        })
        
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
    """
    trace = Trace("rag_ask", tags=req.tags)
    
    try:
        service = get_rag_service()
        result = service.ask(req.question, req.collection, req.k, trace)
        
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
    tags: str = Form(""),
):
    """一次性 RAG：上传 PDF + 提问（不持久化）。"""
    tag_list = [t.strip() for t in tags.split(",") if t.strip()]
    trace = Trace("rag_ask_with_pdf", tags=tag_list)
    
    try:
        content = await file.read()
        service = get_rag_service()
        result = service.ask_with_pdf(question, content, trace)
        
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
    tags: str = Form(""),
):
    """数据分析。
    
    上传 CSV，用自然语言提问，返回分析结果和生成的代码。
    """
    tag_list = [t.strip() for t in tags.split(",") if t.strip()]
    trace = Trace("agent_analyze", tags=tag_list)
    
    try:
        content = await file.read()
        service = get_agent_service()
        result = service.analyze_csv(content, question, trace)
        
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
    tags: str = Form(""),
):
    """图片信息提取。
    
    上传图片，用自然语言提问，返回结构化 JSON 和答案。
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
            result = service.extract(tmp_path, question, trace)
            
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
