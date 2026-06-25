"""
vision_service.py — Vision 多模态提取服务

职责：
1. 图片识别（Vision 模型）
2. 结构化 JSON 输出（contract）
3. 可选：JSON → 交付物（文案/报告）

核心思想：
- 两阶段分离：识图一步 + 生成一步
- 出错时能精确定位是"没看懂图"还是"JSON 解析失败"
"""

import json
import os
import re
from typing import Any, Dict, Optional

from langchain_community.chat_models import ChatTongyi
from langchain_core.messages import HumanMessage

from backend.config import get_config
from backend.trace import Trace


def extract_json(text: str) -> str:
    """从 LLM 输出中提取 JSON。"""
    t = (text or "").strip()
    t = re.sub(r"^```(?:json)?\s*", "", t, flags=re.IGNORECASE)
    t = re.sub(r"\s*```$", "", t)
    m = re.search(r"\{.*\}", t, flags=re.S)
    return m.group(0) if m else t


class VisionService:
    """Vision 多模态提取服务。
    
    使用方式：
        service = VisionService()
        result = service.extract("invoice.png", "这张发票的金额是多少？")
        print(result["answer"])
        print(result["contract"])
    """
    
    def __init__(self):
        cfg = get_config()
        self.vision_llm = ChatTongyi(
            model=cfg.vision_model,
            temperature=0,
        )
        self.writer_llm = ChatTongyi(
            model=cfg.llm_model,
            temperature=0,
        )
    
    def _build_image_path(self, image_path: str) -> str:
        """构造 file:// 路径（通义千问 Vision 需要）。"""
        if not image_path.startswith("file://"):
            return f"file://{os.path.abspath(image_path)}"
        return image_path
    
    def extract(
        self,
        image_path: str,
        question: str,
        conversation_context: str = "",
        trace: Optional[Trace] = None,
    ) -> Dict[str, Any]:
        """从图片中提取信息。

        Args:
            image_path: 图片路径（本地文件）
            question: 用户的问题
            conversation_context: 对话历史上下文
            trace: 可选的 Trace 实例

        Returns:
            dict: {"answer": 答案, "contract": 结构化 JSON}
        """
        # Step 1: 构造 file:// 路径
        image_path = self._build_image_path(image_path)

        # Step 2: 调用 Vision 模型（注入对话上下文）
        conv_section = ""
        if conversation_context:
            conv_section = f"[对话上下文]\n以下是用户之前的对话，当前问题是此对话的延续：\n{conversation_context}\n\n"

        prompt = (
            f"{conv_section}你是识图助手。请根据图片内容回答：{question}\n"
            '请严格输出 JSON：{"summary": "图片内容概述", "entities": ["识别出的实体"], "answer": "针对问题的答案"}'
        )
        if conversation_context:
            prompt += "\n注意：用户的问题可能是对之前图片识别结果的追问，请结合对话上下文理解。"

        msg = HumanMessage(content=[
            {"text": prompt},
            {"image": image_path},
        ])

        resp = self.vision_llm.invoke([msg])

        if trace:
            trace.mark("vision_extract", True, {})

        # Step 3: 提取 JSON
        text = resp.content[0]["text"] if isinstance(resp.content, list) else resp.content

        try:
            obj = json.loads(extract_json(text))
        except json.JSONDecodeError as e:
            if trace:
                trace.mark("json_parse", False, {"error": str(e)})
            # 降级：直接返回原始文本
            return {
                "answer": text,
                "contract": {"raw": text},
            }

        if trace:
            trace.mark("json_parse", True, {"keys": list(obj.keys())})

        return {
            "answer": obj.get("answer", obj.get("summary", "")),
            "contract": obj,
        }
    
    def extract_invoice(
        self,
        image_path: str,
        trace: Optional[Trace] = None,
    ) -> Dict[str, Any]:
        """专门提取发票信息。
        
        Args:
            image_path: 发票图片路径
            trace: 可选的 Trace 实例
            
        Returns:
            dict: {"title": 抬头, "amount": 金额, "tax_id": 税号, "date": 日期, ...}
        """
        image_path = self._build_image_path(image_path)
        
        prompt = (
            "你是发票识别助手。请识别这张发票中的关键信息。\n"
            '请严格输出 JSON：{"title": "发票抬头", "amount": "金额", "tax_id": "税号", "date": "日期", "items": ["商品/服务列表"]}'
        )
        
        msg = HumanMessage(content=[
            {"text": prompt},
            {"image": image_path},
        ])
        
        resp = self.vision_llm.invoke([msg])
        
        if trace:
            trace.mark("vision_extract", True, {"type": "invoice"})
        
        text = resp.content[0]["text"] if isinstance(resp.content, list) else resp.content
        
        try:
            obj = json.loads(extract_json(text))
        except json.JSONDecodeError:
            obj = {"raw": text}
        
        if trace:
            trace.mark("json_parse", True, {})
        
        return obj
    
    def generate_deliverable(
        self,
        contract: Dict[str, Any],
        template: str = "商品介绍",
        trace: Optional[Trace] = None,
    ) -> str:
        """根据 contract 生成交付物（文案/报告）。
        
        Args:
            contract: 结构化 JSON
            template: 交付物类型（如"商品介绍"、"报告"）
            trace: 可选的 Trace 实例
            
        Returns:
            str: 生成的交付物文本
        """
        prompt = (
            f"你是运营文案专家。请根据以下 JSON 生成一段 {template}，80 字以内，强调卖点，输出纯文本：\n\n"
            f"JSON={json.dumps(contract, ensure_ascii=False)}"
        )
        
        resp = self.writer_llm.invoke(prompt)
        result = resp.content if isinstance(resp.content, str) else resp.content[0].get("text", "")
        
        if trace:
            trace.mark("generate_deliverable", True, {"chars": len(result)})
        
        return result
