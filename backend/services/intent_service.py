"""
intent_service.py — 意图识别服务

职责：
1. 将用户自然语言输入解析为结构化 JSON（intent/slots/confidence）
2. 支持多意图识别
3. 提供槽位补全检查

核心思想：
- 让 LLM 先输出"可执行的 JSON 合同"，而不是直接自由回答
- 这样才能做：路由、补槽追问、低置信度兜底
"""

import json
import re
from typing import List, Literal, Optional

from langchain_community.chat_models import ChatTongyi
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field, ValidationError

from backend.config import get_config


# ─────────────────────────────────────────────────────────────
# 数据模型
# ─────────────────────────────────────────────────────────────

# 意图枚举：只允许这4种意图
IntentName = Literal[
    "rag_qa",         # 知识库问答（RAG）
    "data_agent",     # 数据分析 Agent
    "vision_extract", # 多模态提取（Vision）
    "general",        # 普通闲聊/兜底
]


class IntentSlots(BaseModel):
    """槽位：用于承接 Router 需要的关键参数。
    
    约定：缺失时填 '?'（字符串），便于下游做"补槽追问"。
    """
    query: Optional[str] = None       # 用户的原始问题
    file_path: Optional[str] = None   # CSV 文件路径（数据分析用）
    image_path: Optional[str] = None  # 图片路径（Vision 用）


class IntentResult(BaseModel):
    """意图识别结果：LLM 输出的结构化合同。"""
    intent: List[IntentName] = Field(default_factory=list)
    slots: IntentSlots = Field(default_factory=IntentSlots)
    confidence: float = Field(ge=0.0, le=1.0)


# ─────────────────────────────────────────────────────────────
# Prompt 模板
# ─────────────────────────────────────────────────────────────

INTENT_PROMPT = ChatPromptTemplate.from_messages([
    ("system", 
     "你是企业智能助手【意图识别器】。你必须只输出严格 JSON（不要 Markdown，不要解释）。\n"
     "要求：\n"
     "- 支持多意图（intent 是数组）。\n"
     "- intent 只能取：rag_qa / data_agent / vision_extract / general。\n"
     "- slots 至少包含：query / file_path / image_path。缺失填 '?'。\n"
     "- confidence 为 0~1 的小数。\n"
     "\n"
     "意图判断规则：\n"
     "- 如果用户提到【图片】【照片】【截图】【发票】【文档图片】【这张图】【这个图片】【识别】等，用 vision_extract\n"
     "- 如果用户提到【数据分析】【统计】【画图】【CSV】【表格】等，用 data_agent\n"
     "- 如果用户提到【文档】【PDF】【手册】【规定】【制度】【知识库】等，用 rag_qa\n"
     "- 其他情况用 general\n"
     "\n"
     "特别注意：\n"
     "- 当用户说'这个图片''这张图''这张照片'时，即使没有明确说'识别'，也应该用 vision_extract\n"
     "- 当用户上传了文件并提问时，优先根据文件类型判断意图\n"),
    
    ("human", 
     "用户输入：用条形图展示 furnishingstatus 各类别的数量分布\n"
     "只输出 JSON：\n"
     '{{"intent":["data_agent"],"slots":{{"query":"用条形图展示 furnishingstatus 各类别的数量分布","file_path":"?","image_path":"?"}},"confidence":0.86}}'),
    
    ("human", 
     "用户输入：这张发票截图里金额是多少？\n"
     "只输出 JSON：\n"
     '{{"intent":["vision_extract"],"slots":{{"query":"金额是多少","file_path":"?","image_path":"?"}},"confidence":0.82}}'),
    
    ("human", 
     "用户输入：员工手册里病假最多几天？\n"
     "只输出 JSON：\n"
     '{{"intent":["rag_qa"],"slots":{{"query":"病假最多几天","file_path":"?","image_path":"?"}},"confidence":0.88}}'),
    
    ("human", "用户输入：{input}\n只输出 JSON："),
])


# ─────────────────────────────────────────────────────────────
# 工具函数
# ─────────────────────────────────────────────────────────────

def extract_json(text: str) -> str:
    """从 LLM 输出中提取 JSON。
    
    处理：
    - ```json ... ``` 包裹
    - JSON 前后的解释文字
    """
    t = (text or "").strip()
    t = re.sub(r"^```(?:json)?\s*", "", t, flags=re.IGNORECASE)
    t = re.sub(r"\s*```$", "", t)
    m = re.search(r"\{.*\}", t, flags=re.S)
    return m.group(0) if m else t


def need_slot(value: Optional[str]) -> bool:
    """判断槽位是否缺失。"""
    return (value is None) or (str(value).strip() in {"", "?"})


# ─────────────────────────────────────────────────────────────
# 服务类
# ─────────────────────────────────────────────────────────────

class IntentService:
    """意图识别服务。
    
    使用方式：
        service = IntentService()
        result = service.recognize("统计各部门人数")
        print(result.intent)  # ["data_agent"]
    """
    
    def __init__(self):
        cfg = get_config()
        self.llm = ChatTongyi(
            model=cfg.intent_model,
            temperature=0,
        )
        self.confidence_threshold = cfg.confidence_threshold
    
    def recognize(self, user_input: str) -> IntentResult:
        """识别用户意图。
        
        Args:
            user_input: 用户的自然语言输入
            
        Returns:
            IntentResult: 结构化的意图识别结果
            
        Raises:
            ValidationError: JSON 格式不符合 schema
            json.JSONDecodeError: JSON 解析失败
        """
        resp = (INTENT_PROMPT | self.llm).invoke({"input": user_input})
        raw = json.loads(extract_json(resp.content))
        return IntentResult.model_validate(raw)
    
    def is_low_confidence(self, result: IntentResult) -> bool:
        """判断是否低置信度（需要兜底）。"""
        return result.confidence < self.confidence_threshold or not result.intent
    
    def get_missing_slots(self, result: IntentResult) -> List[str]:
        """获取缺失的槽位列表。"""
        missing = []
        
        for intent in result.intent:
            if intent == "data_agent" and need_slot(result.slots.file_path):
                missing.append("file_path")
            if intent == "vision_extract" and need_slot(result.slots.image_path):
                missing.append("image_path")
        
        return list(set(missing))
    
    def route_description(self, result: IntentResult) -> str:
        """生成路由描述（用于调试/展示）。"""
        if self.is_low_confidence(result):
            return "我没太理解你的需求。你是想：查知识（RAG）/做数据分析（Agent）/识别图片（Vision）吗？"
        
        out = []
        for it in result.intent:
            if it == "rag_qa":
                out.append("[Router] → 走 RAG 检索链路")
            elif it == "data_agent":
                if need_slot(result.slots.file_path):
                    out.append("[Router] 请先提供 CSV 文件")
                else:
                    out.append("[Router] → 走 Data Agent")
            elif it == "vision_extract":
                if need_slot(result.slots.image_path):
                    out.append("[Router] 请先提供图片")
                else:
                    out.append("[Router] → 走 Vision 提取链路")
            else:
                out.append("[Router] → 普通问答")
        
        return "\n".join(out)
