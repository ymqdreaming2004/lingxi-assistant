# 意图识别级联方案（Intent Cascade）· 可执行设计文档

> **目标**：把当前「单次 LLM 调用、无会话状态」的意图识别，升级为「三层级联 + 会话状态感知 + 低置信兜底」的生产级方案。
> **对齐现状**：复用现有 `IntentResult / IntentSlots / IntentName`，保留 `recognize()` 入口向下兼容，仅扩展 `session_id` 可选参数。
> **设计日期**：2026-06-24

---

## 一、整体架构

核心思想：**便宜优先，搞不定再升级；低置信兜底，不硬路由**。

```
用户输入 + session_id
    │
    ▼
【Layer 0 · 确定性快通道（零 LLM）】
  ① 闲聊快通道  →  纯寒暄直接归 general
  ② 关键词规则  →  文件状态 + 关键词命中即判定
  ③ 意图延续    →  追问/延续信号词 → 沿用 last_intent
  ④ Embedding 检索 →  与历史意图做余弦相似度，高相似度命中
  ── 以上任一命中，source 标记，零 LLM 返回 ──
    │ 未命中
    ▼
【Layer 1 · LLM 轻量识别（qwen-turbo，带上下文）】
  注入「last_intent + file_state + last_question」
  解决多轮指代/延续问题
    │ confidence ≥ 阈值 → 采纳
    │ confidence < 阈值
    ▼
【Layer 2 · 完整上下文精识别 + 兜底】
  注入最近 N 轮历史，二次判定
  仍低置信 → need_clarify=True（触发澄清追问，不硬路由）
    │
    ▼
写回会话状态 + 打 trace + 返回 IntentResult
```

---

## 二、模块划分（5 个独立组件，便于单测）

| 组件 | 职责 | 是否调 LLM |
|------|------|-----------|
| `SessionStateStore` | 会话状态存取（Redis/内存降级） | 否 |
| `ChitchatDetector` | 闲聊快通道 | 否 |
| `RuleEngine` | 关键词 + 文件状态规则 | 否 |
| `EmbeddingMatcher` | 意图向量检索（余弦相似度） | 否（用 embedding） |
| `LLMRecognizer` | Layer 1/2 的 LLM 识别 | 是 |

**设计原则**：每个组件单一职责、可独立测试、可单独开关（feature flag）。

---

## 三、数据结构

### 3.1 会话状态（新增）

```python
# session_state.py
from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class SessionState:
    """单会话的意图识别状态，跨轮复用。"""
    last_intent: List[str] = field(default_factory=list)   # 上一轮意图
    last_question: str = ""                                # 上一轮问题（判断延续）
    file_state: dict = field(default_factory=dict)         # {"csv": "sales.csv", "image": "in.png", "pdf": "manual.pdf"}
    updated_at: str = ""
```

### 3.2 意图结果（扩展现有 IntentResult）

```python
# intent_service.py —— 在现有 IntentResult 上加两个字段
class IntentResult(BaseModel):
    intent: List[IntentName] = Field(default_factory=list)
    slots: IntentSlots = Field(default_factory=IntentSlots)
    confidence: float = Field(ge=0.0, le=1.0)
    # ↓ 新增
    source: str = "llm"          # rule / continue / embedding / chitchat / llm / fallback
    need_clarify: bool = False   # 是否触发澄清追问
```

### 3.3 意图向量库（EmbeddingMatcher 用）

```python
# 每个意图维护若干「典型问法」，向量化后存 Chroma，元数据带 intent 标签
{
    "text": "统计各部门人数并画饼图",
    "intent": "data_agent",
    "file_required": "csv"
}
{
    "text": "这张发票的金额是多少",
    "intent": "vision_extract",
    "file_required": "image"
}
```

---

## 四、核心代码骨架

### 4.1 编排层（IntentService 主流程）

```python
class IntentService:
    def __init__(self):
        cfg = get_config()
        self.llm = ChatTongyi(model=cfg.intent_model, temperature=0)
        self.confidence_threshold = cfg.confidence_threshold  # 默认 0.65

        # 注入 5 个组件（每个可单独开关）
        self.session_store = SessionStateStore()
        self.chitchat = ChitchatDetector()
        self.rules = RuleEngine()
        self.embedding_matcher = EmbeddingMatcher()
        # LLM 识别复用 self.llm

    def recognize(self, user_input: str, session_id: Optional[str] = None) -> IntentResult:
        """向下兼容：session_id 可选，不传则无状态识别（旧行为）。"""
        trace = Trace("intent_cascade")
        state = self.session_store.get(session_id) if session_id else None

        # ── Layer 0：确定性快通道（按 ROI 顺序尝试）──
        result = self._try_layer0(user_input, state, trace)
        if result is not None:
            self.session_store.update(session_id, user_input, result)
            return result

        # ── Layer 1：LLM 轻量识别（带上下文）──
        result = self._llm_light(user_input, state, trace)
        if result.confidence >= self.confidence_threshold:
            self.session_store.update(session_id, user_input, result)
            return result

        # ── Layer 2：完整上下文精识别 ──
        history = self._load_history(session_id, max_turns=4)
        result = self._llm_full(user_input, state, history, trace)

        # ── 兜底：仍低置信则触发澄清 ──
        if result.confidence < self.confidence_threshold:
            result.need_clarify = True
            result.source = "fallback"
            trace.mark("fallback_clarify", True, {"conf": result.confidence})

        self.session_store.update(session_id, user_input, result)
        return result

    def _try_layer0(self, text, state, trace):
        """Layer 0 四个短路按顺序尝试，任一命中即返回。"""
        for detector, name in [
            (self.chitchat.detect, "chitchat"),
            (self.rules.match,     "rule"),
            (self._try_continue,   "continue"),
            (self.embedding_matcher.match, "embedding"),
        ]:
            result = detector(text, state)
            if result is not None:
                trace.mark(f"layer0_{name}", True, {"intent": result.intent})
                return result
        return None
```

### 4.2 Layer 0 ① 闲聊快通道

```python
# chitchat.py
import re

CHITCHAT_PATTERNS = [
    r"^(你好|您好|hi|hello|hey)[!！。.?$]*$",
    r"^(谢谢|感谢|多谢|thx|thanks)[!！。.]*$",
    r"^(在吗|在不在|有人吗)[?？]*$",
    r"^(好的|ok|okay|收到|明白)[!！。.]*$",
]
CHITCHAT_RE = [re.compile(p, re.I) for p in CHITCHAT_PATTERNS]

class ChitchatDetector:
    def detect(self, text, state):
        text = (text or "").strip()
        if len(text) < 2:
            return IntentResult(intent=["general"], confidence=1.0, source="chitchat")
        for rx in CHITCHAT_RE:
            if rx.match(text):
                return IntentResult(intent=["general"], confidence=1.0, source="chitchat")
        return None
```

### 4.3 Layer 0 ② 关键词规则引擎

```python
# rule_engine.py
from dataclasses import dataclass
from typing import Callable, Optional
import re

@dataclass
class Rule:
    intent: str
    match_fn: Callable[[str, dict], bool]   # (text, file_state) -> bool
    confidence: float

def _has_file(state, ftype): return bool(state and state.file_state.get(ftype))
def _kw(text, pattern): return bool(re.search(pattern, text))

RULES = [
    # 文件驱动的强信号（最高置信）
    Rule("data_agent",     lambda t, s: _has_file(s, "csv")   and _kw(t, r"统计|画图|分析|分布|相关|均值|求和|排序"), 0.92),
    Rule("vision_extract", lambda t, s: _has_file(s, "image") and _kw(t, r"识别|这张图|这张照片|截图|发票|金额|表格"), 0.90),
    Rule("rag_qa",         lambda t, s: _has_file(s, "pdf")   and _kw(t, r"手册|规定|制度|文档|第.*页"), 0.88),
    # 纯关键词信号（次置信）
    Rule("vision_extract", lambda t, s: _kw(t, r"这张(照片|图片|图)|识别(图片|发票)|发票金额"), 0.85),
    Rule("data_agent",     lambda t, s: _kw(t, r"用(条形图|饼图|柱状图|折线图)|统计.*数量|画出?"), 0.83),
    Rule("rag_qa",         lambda t, s: _kw(t, r"员工手册|病假|事假|年假|.*最多.*天|.*规定"), 0.80),
]

class RuleEngine:
    def match(self, text, state) -> Optional[IntentResult]:
        for rule in RULES:
            if rule.match_fn(text, state.file_state if state else {}):
                return IntentResult(
                    intent=[rule.intent],
                    slots=IntentSlots(query=text),
                    confidence=rule.confidence,
                    source="rule",
                )
        return None
```

### 4.4 Layer 0 ③ 意图延续检测

```python
# 关键：延续信号词 + 有上一轮意图 → 沿用
CONTINUE_RE = re.compile(r"^(那|再|换个|换成|改成|画成|变成|详细点|再.*一些|继续|还有|另外的?)", re.I)

def _try_continue(self, text, state) -> Optional[IntentResult]:
    """延续/追问信号词命中，且有上一轮意图 → 沿用。"""
    if not state or not state.last_intent:
        return None
    if CONTINUE_RE.match(text.strip()):
        return IntentResult(
            intent=list(state.last_intent),
            slots=IntentSlots(query=text),
            confidence=0.85,
            source="continue",
        )
    return None
```

> ⚠️ **风险点**：延续检测可能误判「意图切换」。必须配合 Layer 1/2 的 LLM 复核——若延续判定的意图在后续生成时明显矛盾，应回退。实际中可设延续判定的置信度（0.85）略低于规则强信号，便于被覆盖。

### 4.5 Layer 0 ④ Embedding 相似度匹配

```python
# embedding_matcher.py
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import DashScopeEmbeddings

class EmbeddingMatcher:
    SIM_THRESHOLD = 0.80   # 余弦相似度阈值，需调参

    def __init__(self, persist_dir=".chroma_intent"):
        self.embeddings = DashScopeEmbeddings(model="text-embedding-v2")
        self.store = Chroma(persist_directory=persist_dir, embedding_function=self.embeddings)

    def match(self, text, state) -> Optional[IntentResult]:
        # 检索最相似的典型问法
        results = self.store.similarity_search_with_relevance_scores(text, k=1)
        if not results:
            return None
        doc, score = results[0]
        if score >= self.SIM_THRESHOLD:
            return IntentResult(
                intent=[doc.metadata["intent"]],
                slots=IntentSlots(query=text),
                confidence=score,
                source="embedding",
            )
        return None

    def seed(self, samples: list[dict]):
        """预置典型问法（冷启动数据）。"""
        from langchain_core.documents import Document
        docs = [Document(page_content=s["text"], metadata={"intent": s["intent"]}) for s in samples]
        self.store.add_documents(docs)
```

**冷启动种子数据示例**：
```python
SEED_SAMPLES = [
    {"text": "统计各部门人数并画饼图", "intent": "data_agent"},
    {"text": "这张发票的金额是多少", "intent": "vision_extract"},
    {"text": "员工手册里病假最多几天", "intent": "rag_qa"},
    {"text": "用柱状图展示各类别数量", "intent": "data_agent"},
    {"text": "识别一下这张截图的表格", "intent": "vision_extract"},
    # ... 每个意图 10~20 条
]
```

### 4.6 Layer 1：LLM 轻量识别（带上下文）

```python
INTENT_PROMPT_LIGHT = ChatPromptTemplate.from_messages([
    ("system",
     "你是企业智能助手的意图识别器。只输出严格 JSON（不要 Markdown）。\n\n"
     "【会话上下文】\n"
     "- 上一轮意图：{last_intent}\n"
     "- 当前持有文件：{file_state}\n"
     "- 上一轮问题：{last_question}\n\n"
     "【意图定义】（只能取这4种）\n"
     "- rag_qa：知识库/文档/PDF/手册/规定\n"
     "- data_agent：数据分析/统计/画图/CSV/表格\n"
     "- vision_extract：图片/照片/截图/发票/识别\n"
     "- general：普通闲聊/兜底\n\n"
     "【判断规则】\n"
     "1. 支持多意图（intent 是数组）\n"
     "2. 当前输入若是对上一轮的延续/追问（如'画成饼图''那事假呢''换个角度'），"
     "意图通常沿用上一轮，除非出现明确的新主题\n"
     "3. 若用户持有文件且输入与之相关，优先匹配文件对应意图\n"
     "4. slots 缺失填 '?'，confidence 取 0~1"),
    ("human", "用户输入：{input}\n只输出 JSON："),
])

def _llm_light(self, text, state, trace):
    prompt = INTENT_PROMPT_LIGHT.format_messages(
        last_intent=",".join(state.last_intent) if state and state.last_intent else "无",
        file_state=state.file_state if state else "无",
        last_question=state.last_question if state else "无",
        input=text,
    )
    resp = self.llm.invoke(prompt)
    result = IntentResult.model_validate(json.loads(extract_json(resp.content)))
    result.source = "llm"
    trace.mark("llm_light", True, {"conf": result.confidence, "intent": result.intent})
    return result
```

### 4.7 Layer 2：完整上下文精识别 + 兜底

```python
INTENT_PROMPT_FULL = ChatPromptTemplate.from_messages([
    ("system",
     "你是企业智能助手的意图识别器。结合完整对话历史判断当前输入意图。只输出严格 JSON。\n\n"
     "【最近对话历史】\n{history}\n\n"
     "【意图定义】rag_qa / data_agent / vision_extract / general\n"
     "【规则】支持多意图；slots 缺失填'?'；confidence 取 0~1。"
     "注意消解指代（'那个''它'指代历史中的什么）。"),
    ("human", "当前输入：{input}\n只输出 JSON："),
])

def _llm_full(self, text, state, history, trace):
    history_text = "\n".join([f"{'用户' if m.role=='user' else '助手'}: {m.content[:100]}"
                              for m in history]) if history else "无"
    prompt = INTENT_PROMPT_FULL.format_messages(history=history_text, input=text)
    resp = self.llm.invoke(prompt)
    result = IntentResult.model_validate(json.loads(extract_json(resp.content)))
    result.source = "llm"
    trace.mark("llm_full", True, {"conf": result.confidence})
    return result
```

### 4.8 会话状态存储（Redis 优先，内存降级）

```python
# session_state.py
import json, time
from typing import Optional

class SessionStateStore:
    """Redis 存会话状态，未配置 Redis 时降级为进程内 dict（单机开发用）。"""
    TTL = 3600  # 1 小时

    def __init__(self, redis_client=None):
        self.redis = redis_client
        self._mem = {}  # 降级用

    def get(self, session_id: Optional[str]) -> Optional[SessionState]:
        if not session_id:
            return None
        if self.redis:
            raw = self.redis.get(f"intent_state:{session_id}")
        else:
            raw = self._mem.get(session_id)
        if not raw:
            return None
        d = json.loads(raw) if isinstance(raw, (str, bytes)) else raw
        return SessionState(**d)

    def update(self, session_id: Optional[str], question: str, result: IntentResult):
        if not session_id:
            return
        state = SessionState(
            last_intent=list(result.intent),
            last_question=question,
            file_state=(self.get(session_id) or SessionState()).file_state,
            updated_at=str(int(time.time())),
        )
        payload = json.dumps(state.__dict__, ensure_ascii=False)
        if self.redis:
            self.redis.setex(f"intent_state:{session_id}", self.TTL, payload)
        else:
            self._mem[session_id] = payload
```

### 4.9 调用方改造（main.py）

```python
# /chat 端点里，把 conversation_id 作为 session_id 传入
intent_result = intent_service.recognize(req.question, session_id=req.conversation_id)

# 处理澄清追问（新增分支）
if intent_result.need_clarify:
    return ChatResponse(
        conversation_id=conversation_id,
        answer="我没太理解你的需求。你是想：查知识（RAG）/做数据分析（Agent）/识别图片（Vision）吗？",
        intent=intent_result.intent,
        confidence=intent_result.confidence,
        trace=trace.dump(),
    )
```

---

## 五、关键设计决策与权衡

| 决策点 | 选择 | 理由 |
|--------|------|------|
| 延续检测置信度 | 0.85（低于规则强信号 0.92） | 让延续判定可被更高置信的规则/LLM 覆盖，降低误延续风险 |
| Embedding 阈值 | 0.80（需调参） | 太高漏召回、太低误命中，上线后用 trace 数据校准 |
| Layer 2 历史轮数 | 4 轮 | 平衡 token 成本与指代消解能力 |
| 兜底策略 | `need_clarify=True` 不硬路由 | 宁可问一句，不要乱答——体现「可控性」 |
| 会话状态存储 | Redis 优先 + 内存降级 | 保证开发期零依赖、生产期可扩展 |
| 向下兼容 | `recognize(text)` 不传 session_id 走旧行为 | 不破坏现有调用方 |

---

## 六、可观测性与调优闭环

### 6.1 Trace 字段（每次识别都记录）

```python
trace.dump() 包含：
  - layer0_chitchat / layer0_rule / layer0_continue / layer0_embedding  # 各短路命中情况
  - llm_light / llm_full                                                  # LLM 层置信度
  - fallback_clarify                                                      # 兜底触发
```

### 6.2 上线监控指标

| 指标 | 含义 | 调优动作 |
|------|------|---------|
| Layer 0 综合命中率 | 短路成功占比 | 目标 ≥ 60%；过低说明规则/embedding 覆盖不足，补种子数据 |
| 各 `source` 占比 | chitchat/rule/continue/embedding/llm/fallback 分布 | 据此优化最薄弱的层 |
| LLM 平均调用次数/请求 | 理想 ≤ 1 | Layer 2 触发频繁则调高阈值或补规则 |
| 澄清追问率 | need_clarify 占比 | 目标 < 5%；过高说明意图边界模糊，补 few-shot |
| 各层准确率（抽样人工标注） | 判对/判错 | 准确率低的层重点优化 |

### 6.3 调优闭环

```
trace 日志 → 统计各 source 占比与准确率
    → 找出误判样本（人工标注）
    → 反哺：误判补规则 / 低召回补 embedding 种子 / Prompt 补 few-shot
    → 重新观测
```

---

## 七、落地路线（按 ROI 分阶段）

### 阶段 1（1~2 天，立竿见影）
- 实现 `IntentResult` 扩展（加 source / need_clarify）
- 实现 ChitchatDetector + RuleEngine（Layer 0 ①②）
- 改造 `recognize()` 编排，接入 session_id
- **收益**：闲聊 + 关键词场景零 LLM，预计省 30%+ 调用

### 阶段 2（2~3 天）
- 实现 `_try_continue`（Layer 0 ③）
- 实现 SessionStateStore（Redis 优先 + 内存降级）
- 实现 Layer 1 带 last_intent 的 Prompt
- **收益**：多轮延续场景正确识别，预计再省 20%+ 调用

### 阶段 3（3~5 天）
- 实现 EmbeddingMatcher + 冷启动种子数据
- 实现 Layer 2 完整上下文 + 澄清兜底
- 接入 trace 监控，建立调优闭环
- **收益**：模糊问题准确率提升，端到端可控

---

## 八、风险与缓解

| 风险 | 缓解 |
|------|------|
| 延续检测误判意图切换 | 延续置信度（0.85）< 规则强信号（0.92），可被覆盖；LLM 层复核 |
| Embedding 冷启动不足 | 阶段 3 上线前预置每意图 10~20 条种子；持续从 trace 补充 |
| 规则腐化（业务变更） | trace 监控规则命中率，定期清理失效规则 |
| Redis 不可用 | 内存降级保证功能可用；Redis 只影响多实例共享 |
| 澄清追问打扰用户 | 设 need_clarify 上限（如连续 2 次低置信才追问），或提供快捷选项 |

---

## 九、一句话总结

> 本方案把意图识别从「单次 LLM 全调」升级为「**三层级联 + 会话状态感知 + 低置信兜底**」：Layer 0 用闲聊/规则/延续/Embedding 四种确定性快通道零 LLM 拦截高频意图，Layer 1 用 qwen-turbo 带 last_intent 解决多轮指代，Layer 2 仅在低置信时注入完整历史并触发澄清而非硬路由。每层带 source 标记和 trace，形成「观测→调优→再观测」闭环。核心原则：**便宜优先、按需升级、低置信兜底、向下兼容**。

---

**附：与现有代码的对接点**
- `IntentResult` / `IntentSlots` / `IntentName`：复用，仅扩展两个字段
- `recognize(user_input)` → `recognize(user_input, session_id=None)`：向下兼容
- `extract_json()` / `need_slot()` / `route_description()`：原样复用
- `main.py /chat`：调用处增加 `session_id` 传参 + `need_clarify` 分支处理
