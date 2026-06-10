# 🤖 SynapseAI - 灵犀智助

> **企业级 AI 智能助手平台 | Enterprise AI Copilot Platform**

[![Python](https://img.shields.io/badge/Python-3.12+-blue.svg)](https://www.python.org/)[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com/)[![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-red.svg)](https://streamlit.io/)[![LangChain](https://img.shields.io/badge/LangChain-1.0+-orange.svg)](https://www.langchain.com/)[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

* * *

## 项目简介

**SynapseAI（灵犀智助）** 是一个企业级 AI 智能助手平台，采用前后端分离架构，整合了 **RAG 检索增强生成**、**数据分析 Agent**、**视觉理解** 和 **意图识别路由** 四大核心能力。

项目基于 LangChain 框架开发，通过智能意图识别将用户自然语言输入精准路由到对应的处理链路，实现可控、可观测、可扩展的企业级 AI 应用。

### ✨ 核心特性

* 🎯 **智能意图识别** - 将用户输入解析为结构化 JSON（intent/slots/confidence）
* 📚 **RAG 问答系统** - 基于 PDF 文档的向量检索与引用回答
* **数据分析 Agent** - 自然语言转 Pandas 代码，自动生成图表
* ️ **视觉信息提取** - 从图片中提取结构化数据
* 🔍 **全链路 Trace** - 每个请求生成 trace_id，记录各阶段耗时和错误
* ️ **前后端分离** - RESTful API 架构，易于扩展和部署

* * *

## 🏗️ 系统架构

    ┌─────────────────────────────────────────────────────────────────────┐
    │  前端层: frontend/app.py (Streamlit)                                 │
    │       ↓ HTTP                                                        │
    │  API 层: backend/main.py (FastAPI)                                  │
    │       ↓                                                             │
    │  Service 层:                                                        │
    │  ┌─────────────┬─────────────┬─────────────┬─────────────         │
    │  │IntentService│ RagService  │AgentService │VisionService│         │
    │  └─────────────┴─────────────┴─────────────┴─────────────         │
    │       ↓                                                             │
    │  基础设施: Chroma 向量库 / DashScope API / TraceManager             │
    └─────────────────────────────────────────────────────────────────────┘

### 架构设计思想

**为什么"先结构化，再回答"？**

1. **可控** - 明确知道模型要做什么（intent），避免自由发挥
2. **可观测** - 每一步都有 trace，出错能快速定位
3. **可扩展** - 新增能力只需添加一个 intent 分支
4. **可兜底** - 低置信度可转人工或提示用户换问法

* * *

## 🛠️ 技术栈

### 后端技术栈

| 类别          | 技术               | 版本         | 说明               |
| ----------- | ---------------- | ---------- | ---------------- |
| **Web 框架**  | FastAPI          | >= 0.104.0 | 高性能异步 Web API 框架 |
| **API 服务器** | Uvicorn          | >= 0.24.0  | ASGI 服务器         |
| **AI 框架**   | LangChain        | >= 0.1.0   | 大语言应用开发框架        |
| **LLM SDK** | DashScope        | >= 1.14.0  | 通义千问 API 客户端     |
| **向量数据库**   | ChromaDB         | >= 0.4.0   | 嵌入式向量数据库         |
| **数据处理**    | Pandas           | >= 2.0.0   | 数据分析库            |
| **数值计算**    | NumPy            | >= 1.24.0  | 科学计算库            |
| **数据校验**    | Pydantic         | >= 2.0.0   | 数据验证和序列化         |
| **文档解析**    | PyMuPDF          | >= 1.23.0  | PDF 文档处理         |
| **环境变量**    | python-dotenv    | >= 1.0.0   | 环境变量管理           |
| **文件上传**    | python-multipart | >= 0.0.6   | 文件上传支持           |

### 前端技术栈

| 类别           | 技术            | 版本        | 说明              |
| ------------ | ------------- | --------- | --------------- |
| **Web UI**   | Streamlit     | >= 1.28.0 | Python Web 应用框架 |
| **HTTP 客户端** | Requests      | >= 2.31.0 | API 调用          |
| **数据处理**     | Pandas        | >= 2.0.0  | 数据展示            |
| **环境变量**     | python-dotenv | >= 1.0.0  | 配置管理            |

### 运行环境

* **Python**: >= 3.12
* **操作系统**: Windows / Linux / macOS
* **API 密钥**: DashScope API Key / OpenAI API Key（可选）

* * *

## 项目结构

    SynapseAI/
    ├── backend/               # 后端服务（FastAPI + Services）
    │   ├── main.py            # API 启动入口
    │   ├── config.py          # 配置管理
    │   ├── trace.py           # 全链路 Trace
    │   ├── services/          # 业务逻辑层
    │   │   ├── __init__.py
    │   │   ├── intent_service.py   # 意图识别服务
    │   │   ├── rag_service.py      # RAG 服务
    │   │   ├── agent_service.py    # 数据分析服务
    │   │   └── vision_service.py   # 视觉服务
    │   ├── requirements.txt   # 后端依赖
    │   └── .env.example       # 后端环境变量示例
    ── frontend/              # 前端界面（Streamlit）
    │   ├── app.py             # Streamlit 前端（通过 HTTP 访问后端 API）
    │   ├── requirements.txt   # 前端依赖
    │   ── .env.example       # 前端环境变量示例
    ├── data/                  # 数据目录
    │   ├── documents/         # 文档存储
    │   └── uploads/          # 上传文件临时目录
    ├── pyproject.toml         # Python 项目配置
    ├── uv.lock               # uv 依赖锁定文件
    └── README.md             # 项目说明文档

* * *

## 🚀 快速开始

### 环境要求

* Python 3.12+
* pip 或 uv 包管理器
* DashScope API Key（通义千问）

### 1. 安装依赖

    # 使用 pip
    pip install -r backend/requirements.txt
    pip install -r frontend/requirements.txt
    
    # 或使用 uv（推荐）
    uv pip install -r backend/requirements.txt
    uv pip install -r frontend/requirements.txt

### 2. 配置环境变量

    # 后端配置
    cd backend
    cp .env.example .env
    # 在 .env 中填入 DASHSCOPE_API_KEY
    
    # 前端配置
    cd ../frontend
    cp .env.example .env
    # 配置 API_BASE_URL（默认 http://localhost:8000）

### 3. 启动服务

**终端 1 - 启动后端 API：**
    cd backend
    uvicorn main:app --port 8000 --reload

**终端 2 - 启动前端 UI：**
    cd frontend
    streamlit run app.py

### 4. 访问应用

* **前端界面**: http://localhost:8501
* **API 文档**: http://localhost:8000/docs
* **ReDoc 文档**: http://localhost:8000/redoc

* * *

## API 接口

| 端点                  | 方法   | 说明                   | 请求参数                    |
| ------------------- | ---- | -------------------- | ----------------------- |
| `/health`           | GET  | 健康检查                 | -                       |
| `/intent/recognize` | POST | 意图识别                 | question (str)          |
| `/rag/ingest`       | POST | 导入 PDF 到向量库          | file (PDF)              |
| `/rag/ask`          | POST | RAG 问答               | question, collection, k |
| `/rag/ask_with_pdf` | POST | 一次性 RAG（上传 PDF + 提问） | file, question          |
| `/agent/analyze`    | POST | 数据分析                 | file (CSV), question    |
| `/vision/extract`   | POST | 图片信息提取               | file (Image), question  |

### 意图识别示例

**请求：**
    curl -X POST http://localhost:8000/intent/recognize \
      -H "Content-Type: application/json" \
      -d '{"question": "员工手册里病假最多几天？"}'

**响应：**
    {
      "intent": ["rag_qa"],
      "slots": {
        "query": "员工病假最多几天？",
        "file_path": "?",
        "image_path": "?"
      },
      "confidence": 0.85,
      "route_description": "检测到 RAG 问答意图，将检索知识库回答",
      "trace": {
        "trace_id": "t-abc123",
        "events": [...],
        "total_ms": 1200,
        "ok": true
      }
    }

* * *

## 🎯 核心能力

### 1. 意图识别路由

将用户自然语言输入解析为结构化 JSON：
    {
      "intent": ["rag_qa"],
      "slots": {
        "query": "员工病假最多几天？",
        "file_path": "?",
        "image_path": "?"
      },
      "confidence": 0.85
    }

### 2. RAG 检索增强问答

**工作流程：**

1. 上传 PDF 文档并构建向量索引
2. 用户提问时检索相关文档片段
3. 结合检索结果生成回答
4. 返回引用来源和页码

**特点：**

* 支持多文档管理
* 引用来源可追溯
* 可调节检索参数（k 值、相似度阈值）

### 3. 数据分析 Agent

**工作流程：**

1. 上传 CSV 数据文件
2. 自然语言提问
3. 自动生成 Pandas 代码
4. 执行代码并返回结果
5. 可选生成可视化图表

**示例：**
    用户：统计 furnishingstatus 各类别的数量并画条形图
    生成代码：df['furnishingstatus'].value_counts().plot(kind='bar')

### 4. 视觉信息提取

**工作流程：**

1. 上传图片（PNG/JPG/WebP）
2. 视觉模型理解图片内容
3. 提取结构化 JSON 数据
4. 结合问题生成回答

**应用场景：**

* 发票金额识别
* 表格数据提取
* 证件信息识别

* * *

## 全链路 Trace

每个请求生成唯一的 `trace_id`，记录完整的处理流程：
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

**优势：**

* 精确定位性能瓶颈
* 快速排查错误原因
* 监控服务质量

* * *

## 💡 使用场景

### 企业知识库问答

* 上传员工手册、技术文档
* 自然语言提问获取答案
* 带引用来源，可追溯

### 数据分析助手

* 上传业务数据 CSV
* 用自然语言查询数据
* 自动生成图表和报告

### 文档信息提取

* 上传发票、合同、证件
* 自动提取关键字段
* 结构化数据存储

* * *

## 📊 性能指标

* **意图识别准确率**: > 85%（取决于 LLM 模型）
* **RAG 检索响应时间**: < 2 秒
* **数据分析生成时间**: < 10 秒（复杂查询可能更长）
* **视觉提取响应时间**: < 5 秒

* * *

## 🛡️ 安全与合规

* ✅ API Key 通过环境变量管理，不硬编码
* ✅ CORS 配置支持跨域访问
* ✅ 文件上传类型校验
* ✅ 请求超时控制
* ✅ 全链路日志记录

* * *

## 📈 未来规划

* [ ] 支持更多 LLM 模型（GPT-4、Claude 等）
* [ ] 增加向量数据库选项（Milvus、Pinecone）
* [ ] 用户认证与权限管理
* [ ] 对话历史管理
* [ ] 多轮对话支持
* [ ] 流式输出（SSE）
* [ ] Docker 容器化部署
* [ ] Kubernetes 编排

* * *

## 贡献指南

欢迎贡献代码、报告问题或提出建议！

1. Fork 本仓库
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

* * *

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

* * *

## 📧 联系方式

* **项目作者**: Your Name
* **邮箱**: your.email@example.com
* **项目地址**: https://github.com/yourusername/synapseai

* * *

## 🙏 致谢

感谢以下开源项目：

* [LangChain](https://www.langchain.com/) - AI 应用开发框架
* [FastAPI](https://fastapi.tiangolo.com/) - 现代 Web API 框架
* [Streamlit](https://streamlit.io/) - 数据应用框架
* [ChromaDB](https://www.trychroma.com/) - 向量数据库
* [DashScope](https://dashscope.aliyun.com/) - 通义千问 API

* * *

**Made with ❤️ and AI**
