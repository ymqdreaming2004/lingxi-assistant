"""
Enterprise AI Copilot · Capstone（第12章：企业级 AI 助手）

本文件是第12章的核心入口，整合了前面所有章节的能力：
- 第3章：对话意图精准识别（先结构化，再回答）
- 第5章：RAG 检索增强生成（PDF → 向量检索 → 带引用回答）
- 第7章：数据分析 Agent（自然语言 → Pandas 代码 → 执行结果）
- 第8章：Vision 多模态提取（图片 → 结构化 JSON → 交付物）

核心设计思想：
┌─────────────────────────────────────────────────────────────────────┐
│  用户输入（自然语言）                                                │
│       ↓                                                             │
│  意图识别器（IntentRecognizer）                                      │
│       ↓                                                             │
│  结构化合同（IntentResult: intent/slots/confidence）                 │
│       ↓                                                             │
│  路由器（Router）                                                    │
│       ↓                                                             │
│  ┌─────────┬─────────┬─────────┬─────────┐                         │
│  │ RAG     │ Agent   │ Vision  │ General │                         │
│  │ (第5章) │ (第7章) │ (第8章) │ (兜底)  │                         │
│  └─────────┴─────────┴─────────┴─────────┘                         │
└─────────────────────────────────────────────────────────────────────┘

为什么要"先结构化，再回答"？
1. 可控：你知道模型要做什么（intent），而不是让它自由发挥
2. 可观测：每一步都有 trace，出错能定位
3. 可扩展：新增能力只需要加一个 intent 分支
4. 可兜底：低置信度可以转人工或提示用户换问法

运行方式：
    export DASHSCOPE_API_KEY="your_key"
    streamlit run main.py

依赖安装：
    pip install streamlit pandas langchain langchain-community dashscope chromadb pymupdf pydantic
"""

# ═══════════════════════════════════════════════════════════════════════════
# 导入区：按功能分组，方便理解每个库的作用
# ═══════════════════════════════════════════════════════════════════════════

# 标准库
import io           # 用于捕获 exec 的 stdout
import json         # JSON 解析（意图识别输出是 JSON）
import os           # 环境变量（API Key）
import re           # 正则表达式（提取 JSON、去掉 ```python 包裹）
import sys          # 重定向 stdout（执行 Pandas 代码时捕获 print 输出）
import tempfile     # 临时文件（保存上传的 PDF/图片）
from typing import List, Literal, Optional  # 类型注解

# 第三方库
import pandas as pd         # 数据分析（DataFrame）
import streamlit as st      # Web UI 框架

# LangChain 相关
from langchain_community.chat_models import ChatTongyi          # 通义千问 LLM
from langchain_community.document_loaders import PyMuPDFLoader  # PDF 加载器
from langchain_community.embeddings import DashScopeEmbeddings  # DashScope 向量化
from langchain_community.vectorstores import Chroma             # 向量数据库
from langchain_core.messages import HumanMessage               # 多模态消息
from langchain_core.prompts import ChatPromptTemplate          # Prompt 模板
from langchain_text_splitters import RecursiveCharacterTextSplitter  # 文本切分

# Pydantic：用于定义结构化数据模型（意图识别的 JSON 合同）
from pydantic import BaseModel, Field, ValidationError


# ═══════════════════════════════════════════════════════════════════════════
# 第1部分：意图识别（Intent Recognition）
# ═══════════════════════════════════════════════════════════════════════════
# 
# 核心思想：让 LLM 先输出"可执行的 JSON 合同"，而不是直接自由回答。
# 这样你才能做：
#   1）路由（RAG / Agent / Vision / 普通问答）
#   2）补槽（缺订单号就追问，而不是编造）
#   3）兜底（低置信度转人工/提示用户换问法）
#
# JSON 合同格式：
# {
#     "intent": ["rag_qa"],           // 意图列表（支持多意图）
#     "slots": {                       // 槽位（任务执行需要的参数）
#         "query": "员工病假最多几天？",
#         "file_path": "?",           // 缺失填 "?"
#         "image_path": "?"
#     },
#     "confidence": 0.85              // 置信度（0~1）
# }
# ═══════════════════════════════════════════════════════════════════════════

# 意图枚举：只允许这4种意图，避免模型输出乱七八糟的值
IntentName = Literal[
    "rag_qa",         # 知识库问答（第5章）：需要 PDF 文档
    "data_agent",     # 数据分析 Agent（第7章）：需要 CSV 文件
    "vision_extract", # 多模态提取（第8章）：需要图片
    "general",        # 普通闲聊/兜底：直接调用 LLM
]


class IntentSlots(BaseModel):
    """槽位：用于承接 Router 需要的关键参数。
    
    设计原则：
    - 缺失时填 '?'（字符串），便于下游做"补槽追问"
    - 即使不需要也可以为空，但字段存在更利于统一处理
    
    为什么用 Pydantic？
    - 自动校验类型（比如 confidence 必须是 0~1 的 float）
    - 自动生成 JSON Schema（可以给 LLM 看）
    - 解析失败会抛 ValidationError，方便统一处理
    """
    query: Optional[str] = None       # 用户的原始问题
    file_path: Optional[str] = None   # CSV 文件路径（数据分析用）
    image_path: Optional[str] = None  # 图片路径（Vision 用）


class IntentResult(BaseModel):
    """意图识别结果：LLM 输出的结构化合同。
    
    字段说明：
    - intent: 意图列表（支持多意图，比如"查物流+改地址"）
    - slots: 槽位（任务执行需要的参数）
    - confidence: 置信度（0~1，低于阈值可以兜底）
    """
    intent: List[IntentName] = Field(default_factory=list)
    slots: IntentSlots = Field(default_factory=IntentSlots)
    confidence: float = Field(ge=0.0, le=1.0)  # ge=大于等于，le=小于等于


# Prompt 模板：强约束 + few-shot
# 
# 设计要点：
# 1. system 消息明确"只输出 JSON，不要解释"
# 2. few-shot 示例覆盖常见场景（数据分析、Vision、RAG）
# 3. 最后一个 human 消息是用户输入的占位符
INTENT_PROMPT = ChatPromptTemplate.from_messages([
    # System 消息：告诉模型它的角色和输出格式
    ("system", 
     "你是企业智能助手【意图识别器】。你必须只输出严格 JSON（不要 Markdown，不要解释）。\n"
     "要求：\n"
     "- 支持多意图（intent 是数组）。\n"
     "- intent 只能取：rag_qa / data_agent / vision_extract / general。\n"
     "- slots 至少包含：query / file_path / image_path。缺失填 '?'。\n"
     "- confidence 为 0~1 的小数。\n"
     "\n"
     "意图判断规则：\n"
     "- 如果用户提到【数据分析】【统计】【画图】【CSV】等，用 data_agent\n"
     "- 如果用户提到【图片】【发票】【截图】【识别】等，用 vision_extract\n"
     "- 如果用户提到【文档】【PDF】【手册】【规定】等，用 rag_qa\n"
     "- 其他情况用 general\n"),
    
    # Few-shot 示例1：数据分析场景
    ("human", 
     "用户输入：用条形图展示 furnishingstatus 各类别的数量分布\n"
     "只输出 JSON：\n"
     '{{"intent":["data_agent"],"slots":{{"query":"用条形图展示 furnishingstatus 各类别的数量分布","file_path":"?","image_path":"?"}},"confidence":0.86}}'),
    
    # Few-shot 示例2：Vision 场景
    ("human", 
     "用户输入：这张发票截图里金额是多少？\n"
     "只输出 JSON：\n"
     '{{"intent":["vision_extract"],"slots":{{"query":"金额是多少","file_path":"?","image_path":"?"}},"confidence":0.82}}'),
    
    # Few-shot 示例3：RAG 场景
    ("human", 
     "用户输入：员工手册里病假最多几天？\n"
     "只输出 JSON：\n"
     '{{"intent":["rag_qa"],"slots":{{"query":"病假最多几天","file_path":"?","image_path":"?"}},"confidence":0.88}}'),
    
    # 用户输入占位符（运行时会被替换）
    ("human", "用户输入：{input}\n只输出 JSON："),
])


def extract_json(text: str) -> str:
    """从 LLM 输出中提取 JSON。
    
    为什么需要这个函数？
    - LLM 有时会输出 ```json ... ``` 包裹的内容
    - LLM 有时会在 JSON 前后加解释文字
    - 我们需要容错处理，只提取 { ... } 部分
    
    Args:
        text: LLM 的原始输出
        
    Returns:
        提取出的 JSON 字符串
    """
    # 去掉首尾空白
    t = (text or "").strip()
    
    # 去掉 ```json 或 ``` 包裹
    t = re.sub(r"^```(?:json)?\s*", "", t, flags=re.IGNORECASE)
    t = re.sub(r"\s*```$", "", t)
    
    # 用正则提取 { ... } 部分（支持多行）
    m = re.search(r"\{.*\}", t, flags=re.S)
    return m.group(0) if m else t


def recognize_intent(user_input: str) -> IntentResult:
    """识别用户意图：自然语言 → 结构化 JSON 合同。
    
    这是整个系统的"入口"：
    1. 用 INTENT_PROMPT 构造 Prompt
    2. 调用通义千问（qwen-turbo，速度快、成本低）
    3. 从输出中提取 JSON
    4. 用 Pydantic 校验并返回 IntentResult
    
    Args:
        user_input: 用户的自然语言输入
        
    Returns:
        IntentResult: 结构化的意图识别结果
        
    Raises:
        ValidationError: JSON 格式不符合 IntentResult 的 schema
        json.JSONDecodeError: JSON 解析失败
    """
    # 初始化 LLM（temperature=0 确保输出稳定）
    llm = ChatTongyi(model="qwen-turbo", temperature=0)
    
    # 构造 Prompt 并调用 LLM
    # INTENT_PROMPT | llm 是 LangChain 的 LCEL 语法，等价于 chain = INTENT_PROMPT.pipe(llm)
    resp = (INTENT_PROMPT | llm).invoke({"input": user_input})
    
    # 提取 JSON 并解析
    raw = json.loads(extract_json(resp.content))
    
    # 用 Pydantic 校验（如果字段缺失或类型错误会抛 ValidationError）
    return IntentResult.model_validate(raw)


# ═══════════════════════════════════════════════════════════════════════════
# 第2部分：路由器（Router）
# ═══════════════════════════════════════════════════════════════════════════
#
# 路由器的职责：
# 1. 根据 intent 决定走哪条链路
# 2. 检查槽位是否完整（缺失则提示用户补充）
# 3. 低置信度兜底（转人工/提示用户换问法）
# ═══════════════════════════════════════════════════════════════════════════

# 置信度阈值：低于这个值就兜底
CONFIDENCE_THRESHOLD = 0.65


def need_slot(value: Optional[str]) -> bool:
    """判断槽位是否缺失。
    
    约定：缺失时填 '?'（字符串），所以需要检查：
    - None
    - 空字符串
    - '?'
    """
    return (value is None) or (str(value).strip() in {"", "?"})


def route(ir: IntentResult) -> str:
    """路由器：根据意图决定走哪条链路。
    
    这个函数只做"路由决策"，不做真正的执行。
    真正的执行在 main() 函数里，根据 intent 调用对应的能力函数。
    
    Args:
        ir: 意图识别结果
        
    Returns:
        路由说明（用于调试/展示）
    """
    # 低置信度兜底
    if ir.confidence < CONFIDENCE_THRESHOLD or not ir.intent:
        return "我没太理解你的需求。你是想：查知识（RAG）/做数据分析（Agent）/识别图片（Vision）吗？"
    
    # 多意图按顺序处理
    out = []
    for it in ir.intent:
        if it == "rag_qa":
            out.append("[Router] → 走 RAG 检索链路（第5章）")
        elif it == "data_agent":
            if need_slot(ir.slots.file_path):
                out.append("[Router] 请先提供 CSV 文件，然后我才能做数据分析。")
            else:
                out.append("[Router] → 走 Data Agent（第7章）")
        elif it == "vision_extract":
            if need_slot(ir.slots.image_path):
                out.append("[Router] 请先提供图片，我才能识别并提取结构化信息。")
            else:
                out.append("[Router] → 走 Vision 提取链路（第8章）")
        else:
            out.append("[Router] → 普通问答")
    
    return "\n".join(out)


# ═══════════════════════════════════════════════════════════════════════════
# 第3部分：数据分析 Agent（第7章能力）
# ═══════════════════════════════════════════════════════════════════════════
#
# 核心思想：
# 1. 把 DataFrame 的元信息（列名、类型、样本）给 LLM 看
# 2. LLM 生成 Pandas 代码
# 3. exec 执行代码，捕获 print 输出
#
# 为什么不直接让 LLM 回答？
# - LLM 不知道你的数据长什么样
# - LLM 可能会编造数据
# - 代码执行是确定性的，结果可验证
#
# 安全警告：
# - exec 执行任意代码有安全风险
# - 生产环境建议用沙箱（如 Docker、RestrictedPython）
# ═══════════════════════════════════════════════════════════════════════════

def data_agent_answer(df: pd.DataFrame, question: str) -> dict:
    """数据分析 Agent：自然语言 → Pandas 代码 → 执行结果。
    
    流程：
    1. 构造 DataFrame 元信息（shape、columns、dtypes、sample）
    2. 让 LLM 生成 Pandas 代码
    3. exec 执行代码，捕获 stdout
    4. 返回执行结果和代码
    
    Args:
        df: 用户上传的 DataFrame
        question: 用户的自然语言问题
        
    Returns:
        dict: {"answer": 执行结果, "code": 生成的代码}
    """
    # 检查 API Key
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        return {"answer": "请先配置 DASHSCOPE_API_KEY", "code": ""}
    
    # ─────────────────────────────────────────────────────────────
    # Step 1: 构造 DataFrame 元信息
    # ─────────────────────────────────────────────────────────────
    # 为什么要给 LLM 看元信息？
    # - LLM 不知道你的数据有哪些列
    # - 给它看 sample 可以帮助理解数据格式
    # - dtypes 帮助它知道哪些列是数值、哪些是字符串
    df_meta = {
        "shape": df.shape,                                    # (行数, 列数)
        "columns": list(df.columns),                          # 列名列表
        "dtypes": df.dtypes.astype(str).to_dict(),           # 每列的数据类型
        "sample": df.sample(n=min(5, len(df)), random_state=42).to_string(index=False),  # 随机5行样本
    }
    
    # ─────────────────────────────────────────────────────────────
    # Step 2: 让 LLM 生成 Pandas 代码
    # ─────────────────────────────────────────────────────────────
    llm = ChatTongyi(model="qwen-max", temperature=0)
    
    # Prompt 设计要点：
    # - 明确告诉 LLM 用 df 变量代表 DataFrame
    # - 要求用 print() 输出结果（方便我们捕获）
    # - 只输出代码，不要解释（减少后处理）
    prompt = f"""你是数据分析专家。根据以下 DataFrame 元信息和用户问题，生成 Pandas 代码。

DataFrame 元信息：
- shape: {df_meta['shape']}
- columns: {df_meta['columns']}
- dtypes: {df_meta['dtypes']}
- sample:
{df_meta['sample']}

用户问题：{question}

要求：
1. 只输出 Python 代码，不要解释
2. 代码中用 df 变量代表 DataFrame
3. 最后用 print() 输出结果
4. 如果需要画图，用 matplotlib 并保存到 chart.png
"""
    
    resp = llm.invoke(prompt)
    code = resp.content.strip()
    
    # 去掉 ```python 包裹
    code = re.sub(r"^```(?:python)?\s*", "", code, flags=re.IGNORECASE)
    code = re.sub(r"\s*```$", "", code)
    
    # ─────────────────────────────────────────────────────────────
    # Step 3: 执行代码，捕获 stdout
    # ─────────────────────────────────────────────────────────────
    # 重定向 stdout 到 StringIO，这样 print() 的输出会被捕获
    import numpy as np
    old_stdout = sys.stdout
    sys.stdout = io.StringIO()
    
    try:
        # exec 执行代码
        # 注意：这里传入 df、pd、np 作为全局变量
        exec(code, {"df": df, "pd": pd, "np": np})
        output = sys.stdout.getvalue()
    except Exception as e:
        output = f"执行出错: {e}"
    finally:
        # 恢复 stdout
        sys.stdout = old_stdout
    
    return {"answer": output, "code": code}


# ═══════════════════════════════════════════════════════════════════════════
# 第4部分：Vision 多模态提取（第8章能力）
# ═══════════════════════════════════════════════════════════════════════════
#
# 核心思想：
# 1. 用 Vision 模型（qwen-vl-max）识别图片内容
# 2. 让模型输出结构化 JSON（contract）
# 3. 可选：用 Writer 模型把 JSON 转成交付物（文案/报告）
#
# 为什么要两阶段？
# - 阶段1（识图）出错 → 是"没看懂图"
# - 阶段2（生成）出错 → 是"JSON 解析失败"
# - 分开后，出错能精确定位
# ═══════════════════════════════════════════════════════════════════════════

def vision_extract_answer(image_path: str, question: str) -> dict:
    """Vision 多模态提取：图片 → 结构化 JSON → 答案。
    
    流程：
    1. 构造 file:// 路径（通义千问 Vision 需要）
    2. 用 qwen-vl-max 识图，输出结构化 JSON
    3. 提取 JSON 并返回答案
    
    Args:
        image_path: 图片路径（本地文件）
        question: 用户的问题
        
    Returns:
        dict: {"answer": 答案, "contract": 结构化 JSON}
    """
    # ─────────────────────────────────────────────────────────────
    # Step 1: 构造 file:// 路径
    # ─────────────────────────────────────────────────────────────
    # 通义千问 Vision 模型需要 file:// 协议的本地路径
    if not image_path.startswith("file://"):
        image_path = f"file://{os.path.abspath(image_path)}"
    
    # ─────────────────────────────────────────────────────────────
    # Step 2: 调用 Vision 模型
    # ─────────────────────────────────────────────────────────────
    vision_llm = ChatTongyi(model="qwen-vl-max", temperature=0)
    
    # Prompt 设计：要求输出结构化 JSON
    prompt = (
        f"你是识图助手。请根据图片内容回答：{question}\n"
        '请严格输出 JSON：{"summary": "图片内容概述", "entities": ["识别出的实体列表"], "answer": "针对问题的答案"}'
    )
    
    # 构造多模态消息：文字 + 图片
    msg = HumanMessage(content=[
        {"text": prompt},   # 文字指令
        {"image": image_path},  # 图片输入
    ])
    
    resp = vision_llm.invoke([msg])
    
    # ─────────────────────────────────────────────────────────────
    # Step 3: 提取 JSON
    # ─────────────────────────────────────────────────────────────
    # Vision 模型返回的是 [{"text": "..."}] 格式
    text = resp.content[0]["text"] if isinstance(resp.content, list) else resp.content
    
    # 提取 JSON
    obj = json.loads(extract_json(text))
    
    return {
        "answer": obj.get("answer", obj.get("summary", "")),
        "contract": obj,
    }


# ═══════════════════════════════════════════════════════════════════════════
# 第5部分：RAG 检索增强生成（第5章能力）
# ═══════════════════════════════════════════════════════════════════════════
#
# 核心思想：
# 1. PDF → 切分成 chunks
# 2. chunks → DashScope 向量化 → Chroma 存储
# 3. 用户问题 → 向量检索 → 找到相关 chunks
# 4. 相关 chunks + 问题 → LLM 生成答案
#
# 为什么要 RAG？
# - LLM 不知道你的私有文档内容
# - 直接问 LLM 会"编造"
# - RAG 让答案"有出处、可验证"
# ═══════════════════════════════════════════════════════════════════════════

def rag_answer(question: str, uploaded_pdf=None) -> str:
    """RAG 检索增强生成：PDF → 向量检索 → 带引用回答。
    
    流程：
    1. 加载 PDF + 切分成 chunks
    2. DashScope 向量化 + Chroma 存储
    3. 向量检索找到相关 chunks
    4. 拼接上下文 + LLM 生成答案
    
    Args:
        question: 用户的问题
        uploaded_pdf: 上传的 PDF 文件（Streamlit UploadedFile）
        
    Returns:
        str: 答案 + 来源页码
    """
    # 检查是否上传了 PDF
    if uploaded_pdf is None:
        return "[RAG] 请先上传 PDF 文件，才能进行知识库问答"
    
    # ─────────────────────────────────────────────────────────────
    # Step 1: 加载 PDF + 切分
    # ─────────────────────────────────────────────────────────────
    # 把上传的文件保存到临时文件
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(uploaded_pdf.read())
        tmp_path = tmp.name
    
    # 用 PyMuPDF 加载 PDF
    docs = PyMuPDFLoader(tmp_path).load()
    
    # 切分成 chunks
    # - chunk_size=800: 每个 chunk 最多 800 字符
    # - chunk_overlap=120: 相邻 chunk 重叠 120 字符（防止信息断裂）
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800, 
        chunk_overlap=120,
        separators=["\n\n", "\n", "。", "！", "？", "；", " "],  # 按这些分隔符切分
    )
    chunks = splitter.split_documents(docs)
    
    # ─────────────────────────────────────────────────────────────
    # Step 2: 向量化 + 存储
    # ─────────────────────────────────────────────────────────────
    # 用 DashScope 的 text-embedding-v2 模型向量化
    embeddings = DashScopeEmbeddings(model="text-embedding-v2")
    
    # 存入 Chroma 向量数据库
    store = Chroma.from_documents(chunks, embeddings)
    
    # ─────────────────────────────────────────────────────────────
    # Step 3: 向量检索
    # ─────────────────────────────────────────────────────────────
    # 检索最相关的 4 个 chunks
    retriever = store.as_retriever(search_kwargs={"k": 4})
    results = retriever.invoke(question)
    
    # ─────────────────────────────────────────────────────────────
    # Step 4: 生成答案
    # ─────────────────────────────────────────────────────────────
    # 拼接检索到的 chunks 作为上下文
    context = "\n\n".join([doc.page_content for doc in results])
    
    # 提取来源页码
    sources = [f"[p{doc.metadata.get('page', '?')}]" for doc in results]
    
    # 用 LLM 生成答案
    llm = ChatTongyi(model="qwen-max", temperature=0)
    prompt = f"""根据以下文档内容回答问题。

文档内容：
{context}

问题：{question}

要求：
1. 只根据文档内容回答，不要编造
2. 如果文档中没有相关信息，请说"文档中未找到相关信息"
3. 在答案末尾标注来源页码
"""
    
    resp = llm.invoke(prompt)
    answer = resp.content if isinstance(resp.content, str) else resp.content[0].get("text", "")
    
    return f"{answer}\n\n来源：{', '.join(sources)}"


# ═══════════════════════════════════════════════════════════════════════════
# 第6部分：普通问答（兜底）
# ═══════════════════════════════════════════════════════════════════════════

def general_answer(question: str) -> str:
    """普通问答：直接调用 LLM。
    
    这是兜底方案，当意图识别为 general 时使用。
    """
    llm = ChatTongyi(model="qwen-max", temperature=0.7)  # 稍微提高 temperature，让回答更自然
    resp = llm.invoke(question)
    return resp.content if isinstance(resp.content, str) else resp.content[0].get("text", "")


# ═══════════════════════════════════════════════════════════════════════════
# 第7部分：Streamlit 入口
# ═══════════════════════════════════════════════════════════════════════════
#
# Streamlit 是一个快速构建 Web UI 的框架：
# - st.title() 显示标题
# - st.file_uploader() 上传文件
# - st.text_area() 输入文本
# - st.button() 按钮
# - st.info() / st.success() / st.warning() / st.error() 显示消息
# ═══════════════════════════════════════════════════════════════════════════

def main():
    """Streamlit 主入口。"""
    
    # ─────────────────────────────────────────────────────────────
    # 页面配置
    # ─────────────────────────────────────────────────────────────
    st.set_page_config(
        page_title="Enterprise AI Copilot",  # 浏览器标签页标题
        layout="wide",                        # 宽布局
    )
    st.title("🤖 Enterprise AI Copilot · Capstone")
    st.caption("整合第3/5/7/8章能力：意图识别 → RAG / 数据分析 / Vision / 普通问答")
    
    # ─────────────────────────────────────────────────────────────
    # 侧边栏：API Key 配置
    # ─────────────────────────────────────────────────────────────
    api_key = st.sidebar.text_input("DashScope API Key", type="password")
    st.sidebar.caption("需要配置 DASHSCOPE_API_KEY 或在这里输入")
    if api_key:
        os.environ["DASHSCOPE_API_KEY"] = api_key
    
    # ─────────────────────────────────────────────────────────────
    # 文件上传区
    # ─────────────────────────────────────────────────────────────
    col1, col2, col3 = st.columns(3)
    with col1:
        uploaded_csv = st.file_uploader("📊 上传 CSV（数据分析）", type=["csv"])
    with col2:
        uploaded_pdf = st.file_uploader("📄 上传 PDF（RAG 问答）", type=["pdf"])
    with col3:
        uploaded_img = st.file_uploader("🖼️ 上传图片（Vision）", type=["png", "jpg", "jpeg", "webp"])
    
    # ─────────────────────────────────────────────────────────────
    # 问题输入区
    # ─────────────────────────────────────────────────────────────
    question = st.text_area(
        "输入你的问题",
        height=90,
        placeholder="例如：\n"
                    "- 统计 furnishingstatus 各类别的数量并画条形图\n"
                    "- 这张发票截图里金额是多少？\n"
                    "- 员工手册里病假最多几天？"
    )
    
    go = st.button("🚀 开始", type="primary")
    
    # ─────────────────────────────────────────────────────────────
    # 执行逻辑
    # ─────────────────────────────────────────────────────────────
    if go:
        # 检查 API Key
        if not os.getenv("DASHSCOPE_API_KEY"):
            st.warning("请先输入 DashScope API Key")
            st.stop()
        
        # 检查问题
        if not question.strip():
            st.warning("请输入问题")
            st.stop()
        
        # ─────────────────────────────────────────────────────────
        # Step 1: 意图识别
        # ─────────────────────────────────────────────────────────
        with st.spinner("正在识别意图..."):
            try:
                ir = recognize_intent(question)
            except (ValidationError, json.JSONDecodeError) as e:
                st.error(f"意图识别失败: {e}")
                st.stop()
        
        # 显示意图识别结果
        st.caption(f"🎯 intent={ir.intent} | confidence={ir.confidence:.2f} | slots={ir.slots.model_dump()}")
        
        # ─────────────────────────────────────────────────────────
        # Step 2: 根据意图路由到不同能力
        # ─────────────────────────────────────────────────────────
        for it in ir.intent:
            if it == "rag_qa":
                # RAG 知识库问答
                with st.spinner("正在检索文档并生成答案..."):
                    answer = rag_answer(question, uploaded_pdf)
                st.info(answer)
                
            elif it == "data_agent":
                # 数据分析 Agent
                if uploaded_csv is None:
                    st.warning("请先上传 CSV 文件")
                else:
                    df = pd.read_csv(uploaded_csv)
                    st.dataframe(df.head(), use_container_width=True)
                    
                    with st.spinner("正在生成并执行代码..."):
                        result = data_agent_answer(df, question)
                    
                    # 显示生成的代码
                    with st.expander("📝 生成的代码", expanded=False):
                        st.code(result["code"], language="python")
                    
                    # 显示执行结果
                    st.success(result["answer"])
                    
                    # 如果生成了图表，显示图表
                    if os.path.exists("chart.png"):
                        st.image("chart.png")
                
            elif it == "vision_extract":
                # Vision 多模态提取
                if uploaded_img is None:
                    st.warning("请先上传图片")
                else:
                    # 保存上传的图片到临时文件
                    with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmp:
                        tmp.write(uploaded_img.read())
                        tmp_path = tmp.name
                    
                    # 显示图片
                    st.image(tmp_path, width=400)
                    
                    with st.spinner("正在识别图片..."):
                        result = vision_extract_answer(tmp_path, question)
                    
                    # 显示结构化结果
                    with st.expander("📋 结构化结果（JSON）", expanded=False):
                        st.json(result["contract"])
                    
                    st.success(result["answer"])
                
            else:
                # 普通问答
                with st.spinner("正在生成回答..."):
                    answer = general_answer(question)
                st.info(answer)


# ═══════════════════════════════════════════════════════════════════════════
# 入口
# ═══════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    main()
