# Enterprise AI Copilot · Capstone（第12章）

## 项目简介

这是 LangChain 实战课程的 Capstone 项目，整合了前面所有章节的核心能力：

| 能力 | 来源 | 说明 |
|------|------|------|
| 意图识别 | 第3章 | 用户输入 → 结构化 JSON（intent/slots/confidence） |
| RAG 问答 | 第5章 | PDF → 向量检索 → 带引用回答 |
| 数据分析 | 第7章 | 自然语言 → Pandas 代码 → 执行结果 |
| Vision 提取 | 第8章 | 图片 → 结构化 JSON → 答案 |

## 架构图

```
┌─────────────────────────────────────────────────────────────────────┐
│  前端层: frontend/app.py (Streamlit)                                 │
│       ↓ HTTP                                                        │
│  API 层: backend/main.py (FastAPI)                                  │
│       ↓                                                             │
│  Service 层:                                                        │
│  ┌─────────────┬─────────────┬─────────────┬─────────────┐         │
│  │IntentService│ RagService  │AgentService │VisionService│         │
│  └─────────────┴─────────────┴─────────────┴─────────────┘         │
│       ↓                                                             │
│  基础设施: Chroma 向量库 / DashScope API / TraceManager             │
└─────────────────────────────────────────────────────────────────────┘
```

## 项目结构

```
chapter_12/
├── backend/               # 后端服务（FastAPI + Services）
│   ├── main.py            # API 启动入口
│   ├── config.py          # 配置管理
│   ├── trace.py           # 全链路 Trace
│   ├── services/          # 业务逻辑层
│   ├── requirements.txt   # 后端依赖
│   └── .env.example       # 后端环境变量示例
├── frontend/              # 前端界面（Streamlit）
│   ├── app.py             # Streamlit 前端（通过 HTTP 访问后端 API）
│   ├── requirements.txt   # 前端依赖
│   └── .env.example       # 前端环境变量示例
├── main.py                # 单文件版入口（旧版大一统应用，快速演示）
└── README.md              # 本文件
```

## 快速开始

### 1. 启动后端 API

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env
# 在 .env 中填入 DASHSCOPE_API_KEY
uvicorn main:app --port 8000 --reload
```
后端 API 文档访问：http://localhost:8000/docs

### 2. 启动前端 UI（新开一个终端）

```bash
cd frontend
pip install -r requirements.txt
cp .env.example .env
streamlit run app.py
```
前端 UI 访问：http://localhost:8501

## API 列表（FastAPI）

| 端点 | 方法 | 说明 |
|------|------|------|
| `/health` | GET | 健康检查 |
| `/intent/recognize` | POST | 意图识别 |
| `/rag/ingest` | POST | 导入 PDF 到向量库 |
| `/rag/ask` | POST | RAG 问答 |
| `/rag/ask_with_pdf` | POST | 一次性 RAG（上传 PDF + 提问） |
| `/agent/analyze` | POST | 数据分析（上传 CSV + 提问） |
| `/vision/extract` | POST | 图片信息提取 |

## 使用示例

### 数据分析（上传 CSV）

```bash
curl -X POST http://localhost:8000/agent/analyze \
  -F "file=@data.csv" \
  -F "question=统计各部门人数"
```

### RAG 问答（上传 PDF）

```bash
curl -X POST http://localhost:8000/rag/ask_with_pdf \
  -F "file=@员工手册.pdf" \
  -F "question=病假最多几天？"
```

### Vision 提取（上传图片）

```bash
curl -X POST http://localhost:8000/vision/extract \
  -F "file=@invoice.png" \
  -F "question=这张发票的金额是多少？"
```

## 核心设计思想

### 为什么要"先结构化，再回答"？

1. **可控**：你知道模型要做什么（intent），而不是让它自由发挥
2. **可观测**：每一步都有 trace，出错能定位
3. **可扩展**：新增能力只需要加一个 intent 分支
4. **可兜底**：低置信度可以转人工或提示用户换问法

### 意图识别的 JSON 合同

```json
{
    "intent": ["rag_qa"],
    "slots": {
        "query": "员工病假最多几天？",
        "file_path": "?",
        "image_path": "?"
    },
    "confidence": 0.85
}
```

### 全链路 Trace

每个请求都生成 trace_id，记录各阶段耗时和错误分类：

```json
{
    "trace_id": "t-abc123",
    "name": "rag_ask",
    "events": [
        {"stage": "retrieval", "ok": true, "ms": 120},
        {"stage": "generation", "ok": true, "ms": 1800}
    ],
    "total_ms": 1920,
    "ok": true
}
```

## 面试话术

> "我把用户输入先解析成 intent/slots/confidence 的结构化合同，再由 Router 编排到 RAG/Agent/Vision 等不同链路。这样系统可控、可观测、可扩展，避免一句话直接喂给大模型导致黑盒和跑题。"

## 常见问题

### Q: 意图识别不准怎么办？

A: 
1. 加更多 few-shot 示例
2. 把 JSON 合同写得更严格（字段/类型/白名单）
3. 保留 JSON 提取容错与 schema 校验

### Q: 数据分析执行出错怎么办？

A: 
1. 检查 LLM 生成的代码是否正确
2. 确保 DataFrame 的列名和类型与问题匹配
3. 生产环境建议用沙箱执行代码

### Q: RAG 答案不准确怎么办？

A:
1. 调整 chunk_size 和 chunk_overlap
2. 增加检索的 k 值
3. 使用 Rerank 对检索结果重排序
