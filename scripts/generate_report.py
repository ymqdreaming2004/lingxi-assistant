#!/usr/bin/env python3
"""
generate_report.py -- 灵犀智助 项目设计报告 PDF 生成脚本
ReportLab pipeline: A4, Chinese report with auto-TOC, cover via HTML/Playwright
"""

import os, sys, hashlib

# ═══════════════════════════════════════════════════════════════
# Path setup
# ═══════════════════════════════════════════════════════════════
PDF_SKILL_DIR = r"C:\Users\lenovo\.zcode\cli\plugins\cache\zcode-plugins-official\document-skills\0.1.0\skills\pdf"
_scripts = os.path.join(PDF_SKILL_DIR, "scripts")
if _scripts not in sys.path:
    sys.path.insert(0, _scripts)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)
OUTPUT_DIR = os.path.join(PROJECT_DIR, "reports")
os.chdir(OUTPUT_DIR)

# ═══════════════════════════════════════════════════════════════
# Imports
# ═══════════════════════════════════════════════════════════════
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch, cm, mm
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle,
    HRFlowable, KeepTogether, CondPageBreak
)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily

# ═══════════════════════════════════════════════════════════════
# Color Palette (auto-generated)
# ═══════════════════════════════════════════════════════════════
# Intent: neutral | Mode: minimal | Harmony: split_complementary
ACCENT       = colors.HexColor('#502cbc')
TEXT_PRIMARY  = colors.HexColor('#212324')
TEXT_MUTED    = colors.HexColor('#858d91')
BG_SURFACE    = colors.HexColor('#d6dbde')
BG_PAGE       = colors.HexColor('#edf0f1')

TABLE_HEADER_COLOR = ACCENT
TABLE_HEADER_TEXT  = colors.white
TABLE_ROW_EVEN     = colors.white
TABLE_ROW_ODD      = BG_SURFACE

# ═══════════════════════════════════════════════════════════════
# Font Registration (Windows paths)
# ═══════════════════════════════════════════════════════════════
import ctypes
FONT_DIR = os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts')

pdfmetrics.registerFont(TTFont('Microsoft YaHei', os.path.join(FONT_DIR, 'msyh.ttc'), subfontIndex=0))
pdfmetrics.registerFont(TTFont('SimHei', os.path.join(FONT_DIR, 'simhei.ttf')))
pdfmetrics.registerFont(TTFont('SarasaMonoSC', os.path.join(FONT_DIR, 'consola.ttf')))
pdfmetrics.registerFont(TTFont('Times New Roman', os.path.join(FONT_DIR, 'times.ttf')))
pdfmetrics.registerFont(TTFont('Calibri', os.path.join(FONT_DIR, 'calibri.ttf')))

registerFontFamily('Microsoft YaHei', normal='Microsoft YaHei', bold='Microsoft YaHei')
registerFontFamily('SimHei', normal='SimHei', bold='SimHei')
registerFontFamily('SarasaMonoSC', normal='SarasaMonoSC', bold='SarasaMonoSC')
registerFontFamily('Times New Roman', normal='Times New Roman', bold='Times New Roman')
registerFontFamily('Calibri', normal='Calibri', bold='Calibri')

# ═══════════════════════════════════════════════════════════════
# DocTemplate with TOC support
# ═══════════════════════════════════════════════════════════════
class TocDocTemplate(SimpleDocTemplate):
    def afterFlowable(self, flowable):
        if hasattr(flowable, 'bookmark_name'):
            level = getattr(flowable, 'bookmark_level', 0)
            text = getattr(flowable, 'bookmark_text', '')
            key = getattr(flowable, 'bookmark_key', '')
            self.notify('TOCEntry', (level, text, self.page, key))

# ═══════════════════════════════════════════════════════════════
# Page Setup
# ═══════════════════════════════════════════════════════════════
PAGE_W, PAGE_H = A4
LEFT_MARGIN = 1.0 * inch
RIGHT_MARGIN = 1.0 * inch
TOP_MARGIN = 1.0 * inch
BOTTOM_MARGIN = 1.0 * inch
AVAILABLE_WIDTH = PAGE_W - LEFT_MARGIN - RIGHT_MARGIN
H1_ORPHAN_THRESHOLD = (PAGE_H - TOP_MARGIN - BOTTOM_MARGIN) * 0.15

doc = TocDocTemplate(
    "body.pdf",
    pagesize=A4,
    leftMargin=LEFT_MARGIN,
    rightMargin=RIGHT_MARGIN,
    topMargin=TOP_MARGIN,
    bottomMargin=BOTTOM_MARGIN,
    title="灵犀智助 项目设计报告",
    author="Z.ai",
    creator="Z.ai",
    subject="企业级AI智能助手平台设计报告",
)

# ═══════════════════════════════════════════════════════════════
# Style Definitions
# ═══════════════════════════════════════════════════════════════
styles = getSampleStyleSheet()

# Title (cover title - kept for reference, cover is HTML)
title_style = ParagraphStyle(
    'ReportTitle', fontName='Microsoft YaHei', fontSize=24,
    leading=32, alignment=TA_CENTER, textColor=TEXT_PRIMARY,
    spaceAfter=12, wordWrap='CJK'
)

# H1 Section heading
h1_style = ParagraphStyle(
    'H1', fontName='Microsoft YaHei', fontSize=18,
    leading=26, textColor=ACCENT, spaceBefore=24, spaceAfter=12,
    wordWrap='CJK'
)

# H2 Subsection heading
h2_style = ParagraphStyle(
    'H2', fontName='Microsoft YaHei', fontSize=14,
    leading=22, textColor=TEXT_PRIMARY, spaceBefore=18, spaceAfter=8,
    wordWrap='CJK'
)

# H3 Sub-subsection
h3_style = ParagraphStyle(
    'H3', fontName='SimHei', fontSize=12,
    leading=18, textColor=TEXT_PRIMARY, spaceBefore=12, spaceAfter=6,
    wordWrap='CJK'
)

# Body text
body_style = ParagraphStyle(
    'Body', fontName='SimHei', fontSize=10.5,
    leading=18, textColor=TEXT_PRIMARY, alignment=TA_LEFT,
    spaceBefore=0, spaceAfter=6, wordWrap='CJK',
    firstLineIndent=21
)

# Bullet item
bullet_style = ParagraphStyle(
    'Bullet', fontName='SimHei', fontSize=10.5,
    leading=18, textColor=TEXT_PRIMARY, alignment=TA_LEFT,
    spaceBefore=1, spaceAfter=1, wordWrap='CJK',
    leftIndent=21, bulletIndent=0
)

# Code block style
code_style = ParagraphStyle(
    'Code', fontName='SarasaMonoSC', fontSize=8.5,
    leading=13, textColor=TEXT_PRIMARY, alignment=TA_LEFT,
    spaceBefore=4, spaceAfter=4, wordWrap='CJK',
    leftIndent=14, backColor=colors.Color(0.95, 0.95, 0.95)
)

# Caption (for tables)
caption_style = ParagraphStyle(
    'Caption', fontName='SimHei', fontSize=9,
    leading=13, textColor=TEXT_MUTED, alignment=TA_CENTER,
    spaceBefore=3, spaceAfter=12, wordWrap='CJK'
)

# Table cell styles
table_header_style = ParagraphStyle(
    'TableHeader', fontName='SimHei', fontSize=10,
    leading=14, textColor=colors.white, alignment=TA_CENTER
)
table_cell_style = ParagraphStyle(
    'TableCell', fontName='SimHei', fontSize=9.5,
    leading=14, textColor=TEXT_PRIMARY, alignment=TA_CENTER
)
table_cell_left = ParagraphStyle(
    'TableCellLeft', fontName='SimHei', fontSize=9.5,
    leading=14, textColor=TEXT_PRIMARY, alignment=TA_LEFT
)

# TOC styles
toc_h1_style = ParagraphStyle(
    'TOCHeading1', fontName='Microsoft YaHei', fontSize=12,
    leading=20, leftIndent=20, textColor=TEXT_PRIMARY, wordWrap='CJK'
)
toc_h2_style = ParagraphStyle(
    'TOCHeading2', fontName='SimHei', fontSize=10.5,
    leading=18, leftIndent=40, textColor=TEXT_MUTED, wordWrap='CJK'
)

# ═══════════════════════════════════════════════════════════════
# Helper Functions
# ═══════════════════════════════════════════════════════════════

def add_heading(text, style, level=0):
    """Add a TOC-tracked heading."""
    key = 'h_%s' % hashlib.md5(text.encode()).hexdigest()[:8]
    p = Paragraph('<a name="%s"/><b>%s</b>' % (key, text), style)
    p.bookmark_name = text
    p.bookmark_level = level
    p.bookmark_text = text
    p.bookmark_key = key
    return p

def safe_keep(elements):
    """Wrap in KeepTogether, capped at 40% page height."""
    MAX_KEEP = PAGE_H * 0.4
    total_h = 0
    for el in elements:
        w, h = el.wrap(AVAILABLE_WIDTH, PAGE_H)
        total_h += h
    if total_h <= MAX_KEEP:
        return [KeepTogether(elements)]
    elif len(elements) >= 2:
        return [KeepTogether(elements[:2])] + list(elements[2:])
    return list(elements)

def h1_section(text):
    """H1 section with orphan prevention."""
    return [
        CondPageBreak(H1_ORPHAN_THRESHOLD),
        add_heading(text, h1_style, level=0),
    ]

def h2_section(text):
    """H2 subsection."""
    return [add_heading(text, h2_style, level=1)]

def h3_section(text):
    """H3 sub-subsection."""
    return [add_heading(text, h3_style, level=2)]

def body(text):
    """Body paragraph."""
    return Paragraph(text, body_style)

def bullet(text):
    """Bullet point."""
    return Paragraph(text, bullet_style)

def make_table(headers, rows, col_widths=None):
    """Build a styled table with alternating row colors."""
    header_cells = [Paragraph('<b>%s</b>' % h, table_header_style) for h in headers]
    data = [header_cells]
    for row in rows:
        cells = [Paragraph(str(c), table_cell_style) for c in row]
        data.append(cells)
    
    if col_widths is None:
        col_widths = [AVAILABLE_WIDTH / len(headers)] * len(headers)
    
    tbl = Table(data, colWidths=col_widths, hAlign='CENTER')
    style_cmds = [
        ('BACKGROUND', (0, 0), (-1, 0), TABLE_HEADER_COLOR),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, TEXT_MUTED),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]
    for i in range(1, len(data)):
        if i % 2 == 1:
            style_cmds.append(('BACKGROUND', (0, i), (-1, i), TABLE_ROW_EVEN))
        else:
            style_cmds.append(('BACKGROUND', (0, i), (-1, i), TABLE_ROW_ODD))
    
    tbl.setStyle(TableStyle(style_cmds))
    return tbl

def table_with_caption(headers, rows, caption_text, col_widths=None):
    """Table + centered caption."""
    tbl = make_table(headers, rows, col_widths)
    cap = Paragraph(caption_text, caption_style)
    elements = [Spacer(1, 12), tbl, Spacer(1, 4), cap, Spacer(1, 12)]
    return elements

def divider():
    """Subtle divider line."""
    return HRFlowable(
        width='100%', thickness=0.5,
        color=colors.Color(0.7, 0.7, 0.7),
        spaceBefore=6, spaceAfter=6
    )

def code_block(text):
    """Code block with background."""
    return Paragraph(text, code_style)

story = []

# ═══════════════════════════════════════════════════════════════
# TOC
# ═══════════════════════════════════════════════════════════════
toc = TableOfContents()
toc.levelStyles = [toc_h1_style, toc_h2_style]
story.append(Paragraph('<b>目 录</b>', title_style))
story.append(Spacer(1, 12))
story.append(toc)
story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════
# 第1章 项目设计要求
# ═══════════════════════════════════════════════════════════════

story.extend(h1_section('第1章 项目设计要求'))

story.extend(h2_section('1.1 项目背景与定位'))

story.append(body(
    '灵犀智助是一个企业级AI智能助手平台，采用前后端分离架构，通过意图识别路由将用户自然语言精准分发到对应能力链路，'
    '整合了RAG检索增强问答、数据分析Agent、视觉信息提取和多轮对话记忆四大核心能力。'
))
story.append(body(
    '项目基于LangChain框架开发，遵循"先结构化，再回答"的设计哲学——让模型先输出可执行的结构化合同'
    '（意图/槽位/置信度），再据此路由，实现可控、可观测、可扩展、可兜底的企业级AI应用。'
))
story.append(body(
    '平台的定位为企业级AI Copilot，面向企业知识库问答、业务数据分析、文档信息提取以及多轮连续对话等场景。'
    '后端采用FastAPI，前端采用Streamlit，全部LLM/Embedding/Vision能力通过阿里云DashScope（通义千问）平台提供，'
    '向量库使用嵌入式ChromaDB，对话存储使用SQLite实现零外部依赖。'
))

story.extend(h2_section('1.2 功能需求清单'))

story.extend(table_with_caption(
    ['编号', '功能', '说明', '实现状态'],
    [
        ['F1', '智能意图识别', '自然语言到结构化JSON，支持多意图', '已实现'],
        ['F2', 'RAG文档问答', 'PDF向量检索+带引用溯源的答案生成', '已实现'],
        ['F3', '数据分析Agent', '自然语言到Pandas代码到执行结果+可视化', '已实现'],
        ['F4', '视觉信息提取', '通义千问VL识别图片，输出结构化JSON', '已实现'],
        ['F5', '多轮对话记忆', 'SQLite持久化+Token感知裁剪+LLM自动摘要', 'v2.0新增'],
        ['F6', '全链路Trace', '每个请求trace_id，分阶段耗时+错误分类', '已实现'],
        ['F7', '对话管理CRUD', '创建/查看/列举/删除对话，侧边栏管理', 'v2.0新增'],
    ],
    '表1-1 功能需求清单',
    [AVAILABLE_WIDTH*0.08, AVAILABLE_WIDTH*0.18, AVAILABLE_WIDTH*0.44, AVAILABLE_WIDTH*0.30]
))

story.extend(h2_section('1.3 非功能性需求'))

story.extend(table_with_caption(
    ['维度', '要求', '实现方式'],
    [
        ['可控性', '明确知道模型要做什么，避免自由发挥', '结构化JSON合同+意图路由'],
        ['可观测性', '每一步可追踪，出错能定位', 'Trace全链路追踪'],
        ['可扩展性', '新增能力只需添加intent分支', '四意图枚举+路由分发'],
        ['可兜底', '低置信度不硬路由', '澄清追问+转人工提示'],
        ['安全性', 'API Key不硬编码，文件类型校验', '环境变量+.env gitignore'],
        ['性能', '意图识别<1s，RAG<3s', '轻量模型分层+参数调优'],
    ],
    '表1-2 非功能性需求',
    [AVAILABLE_WIDTH*0.15, AVAILABLE_WIDTH*0.35, AVAILABLE_WIDTH*0.50]
))

story.extend(h2_section('1.4 设计原则'))

story.append(body(
    '"先结构化，再回答"是本项目的核心设计原则。用户自然语言输入首先经过意图识别器，输出结构化JSON合同'
    '（包含intent意图列表、slots槽位参数、confidence置信度），然后由路由器按意图分发到对应能力链路。'
))
story.append(body(
    '这一设计使得系统具备企业软件的可控性：每一步都可审计、可追踪。不直接让LLM自由回答，'
    '而是先输出可执行的结构化合同，基于合同做路由、补槽、兜底。新增能力只需增加一个intent分支，'
    '无需改动现有路由逻辑。低置信度（<0.65）时触发澄清追问，宁可问一句也不乱回答。'
))

story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════
# 第2章 整体方案选择
# ═══════════════════════════════════════════════════════════════

story.extend(h1_section('第2章 整体方案选择'))

story.extend(h2_section('2.1 架构模式选型'))

story.append(body(
    '项目经历了从单体Streamlit到前后端分离的架构演进。早期版本chatbot.py将所有能力（意图识别、RAG、Agent、'
    'Vision）耦合在一个文件中，虽便于快速原型验证，但存在不易扩展、无API复用、前后端耦合等问题，已废弃。'
))
story.append(body(
    '当前架构采用前后端分离模式：后端FastAPI提供RESTful API，前端Streamlit负责UI交互。'
    '这一选型的优势在于前端可独立演进、API可供第三方调用、各层可独立测试。'
))

story.extend(table_with_caption(
    ['方案', '优点', '缺点', '结论'],
    [
        ['单体Streamlit', '快速原型、一个文件搞定', '不易扩展、无API复用', '已废弃'],
        ['前后端分离', '独立演进、API复用、独立测试', '增加部署复杂度', '当前方案'],
    ],
    '表2-1 架构方案对比'
))

story.extend(h2_section('2.2 技术栈选型'))

story.extend(h3_section('2.2.1 后端框架：FastAPI'))
story.append(body(
    '选用FastAPI作为后端Web框架，原因包括：高性能异步、原生Pydantic数据校验、自动生成Swagger文档。'
    '相比Flask（同步、无自动文档）和Django（过重），FastAPI更适合AI微服务场景。'
))

story.extend(h3_section('2.2.2 前端框架：Streamlit'))
story.append(body(
    '选用Streamlit作为前端框架，原因：Python原生Web UI，无需编写HTML/CSS/JS，适合AI数据应用快速开发。'
    '相比Gradio（功能较少）和React/Vue（需前端团队），Streamlit让后端开发者能独立完成全栈。'
))

story.extend(h3_section('2.2.3 AI框架：LangChain'))
story.append(body(
    '选用LangChain作为AI应用开发框架，提供ChatModel、VectorStore、PromptTemplate等标准抽象。'
    '相比LlamaIndex（偏向检索）和原生DashScope SDK（缺少编排能力），LangChain在组件化和可扩展性方面更成熟。'
))

story.extend(h3_section('2.2.4 大模型平台：DashScope（通义千问）'))
story.append(body(
    '选用阿里云DashScope平台，模型种类齐全（qwen-max/turbo/vl-max/text-embedding-v2），中文能力强。'
    '相比OpenAI（网络受限）和文心一言（LangChain集成不完善），DashScope在国内部署场景下更具优势。'
))

story.extend(h3_section('2.2.5 向量数据库：ChromaDB'))
story.append(body(
    '选用ChromaDB作为向量数据库，嵌入式运行、零外部依赖、持久化到磁盘，适合单机场景。'
    '相比Milvus（需独立部署）和Pinecone（SaaS收费），ChromaDB对开发环境更友好。'
))

story.extend(h3_section('2.2.6 对话存储：SQLite'))
story.append(body(
    '选用SQLite作为对话存储，Python内置sqlite3模块、零外部依赖，单机场景足够。'
    '相比PostgreSQL（需独立部署）和Redis（内存成本高），SQLite在零运维方面有明显优势，适合开发和小规模部署。'
))

story.extend(h2_section('2.3 模型选择策略'))

story.extend(table_with_caption(
    ['用途', '模型', '选择理由'],
    [
        ['意图识别', 'qwen-turbo', '轻量、速度快（<1s）、成本低'],
        ['主对话/RAG/Agent', 'qwen-max', '推理能力最强，代码生成质量高'],
        ['视觉识别', 'qwen-vl-max', '多模态视觉专用'],
        ['向量嵌入', 'text-embedding-v2', 'DashScope内置，与LLM同平台'],
        ['对话摘要', 'qwen-turbo', '摘要任务轻量即可，节省成本'],
    ],
    '表2-2 模型选择策略'
))

story.extend(h2_section('2.4 方案对比与取舍'))

story.extend(table_with_caption(
    ['决策点', '选择', '理由'],
    [
        ['Agent代码执行', 'exec直接执行', '当前阶段快速验证，生产需换沙箱'],
        ['记忆存储', 'SQLite单机', '当前阶段零依赖，生产可换Redis+PG'],
        ['前端路由', '前端判断文件类型+专用端点', '降低/chat端点的文件传输复杂度'],
        ['摘要策略', '前60%消息LLM压缩', '保留最近完整对话+节省token'],
    ],
    '表2-3 关键决策与取舍'
))

story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════
# 第3章 系统架构设计
# ═══════════════════════════════════════════════════════════════

story.extend(h1_section('第3章 系统架构设计'))

story.extend(h2_section('3.1 总体架构'))

story.append(body(
    '系统采用四层架构：前端层（Streamlit）、API层（FastAPI）、Service层（业务逻辑）、基础设施层'
    '（DashScope、Chroma、SQLite、TraceManager）。各层职责明确、依赖单向，便于独立开发和测试。'
))

story.append(body(
    '前端层负责UI交互：侧边栏对话管理、聊天渲染、文件上传、多端点调用。'
    'API层负责RESTful端点：/chat统一入口、对话CRUD、原子能力端点。'
    'Service层封装业务逻辑：IntentService（意图识别）、RagService（RAG问答）、'
    'AgentService（数据分析）、VisionService（视觉提取）、MemoryService（对话记忆）。'
    '基础设施层提供底层能力：通义千问LLM/Embedding/Vision、Chroma向量库、SQLite对话库、Trace追踪。'
))

story.extend(h2_section('3.2 前后端分层设计'))

story.extend(table_with_caption(
    ['层', '文件', '职责'],
    [
        ['前端层', 'frontend/app.py', 'Streamlit UI：对话管理、聊天渲染、文件上传'],
        ['API层', 'backend/main.py', 'FastAPI端点：/chat统一入口+对话CRUD+原子能力'],
        ['Service层', 'backend/services/*.py', '业务逻辑：意图识别/RAG/Agent/Vision/Memory'],
        ['数据层', 'backend/models.py', 'Pydantic数据模型：Conversation/Message'],
        ['持久层', 'backend/memory_db.py', 'SQLite DDL+连接工厂'],
        ['配置层', 'backend/config.py', 'AppConfig单例，全部环境变量驱动'],
        ['可观测层', 'backend/trace.py', '全链路Trace：trace_id+分阶段耗时+错误分类'],
    ],
    '表3-1 分层设计',
    [AVAILABLE_WIDTH*0.16, AVAILABLE_WIDTH*0.32, AVAILABLE_WIDTH*0.52]
))

story.extend(h2_section('3.3 核心数据流'))

story.append(body(
    '以统一入口POST /chat为例：第一步，无conversation_id时MemoryService自动创建新对话。'
    '第二步，用户消息写入SQLite。第三步，IntentService进行意图识别，返回结构化JSON。'
    '第四步，MemoryService.build_context()拼出"摘要+最近N轮"的上下文文本。'
    '第五步，按意图路由到对应能力（RAG/Agent/Vision/General）。'
    '第六步，助手回复写入SQLite。第七步，检查是否需要自动摘要。第八步，返回ChatResponse。'
))

story.extend(h2_section('3.4 API接口设计'))

story.extend(h3_section('3.4.1 统一对话入口'))

story.extend(table_with_caption(
    ['方法', '路径', '说明'],
    [
        ['POST', '/chat', '统一对话入口（意图识别+路由+记忆），无conversation_id时自动创建'],
    ],
    '表3-2 统一对话入口'
))

story.extend(h3_section('3.4.2 对话记忆管理端点'))

story.extend(table_with_caption(
    ['方法', '路径', '说明'],
    [
        ['POST', '/conversation/create', '创建新对话'],
        ['GET', '/conversation/{id}', '获取完整对话（含全部消息）'],
        ['GET', '/conversation/{id}/history', '获取裁剪后的历史（给LLM用）'],
        ['POST', '/conversation/{id}/summarize', '手动生成/刷新摘要'],
        ['GET', '/conversations', '列举所有对话（按更新时间倒序）'],
        ['DELETE', '/conversation/{id}', '删除对话（级联删消息）'],
    ],
    '表3-3 对话记忆管理端点'
))

story.extend(h3_section('3.4.3 原子能力端点'))

story.extend(table_with_caption(
    ['方法', '路径', '说明'],
    [
        ['GET', '/health', '健康检查'],
        ['POST', '/intent/recognize', '意图识别'],
        ['POST', '/rag/ingest', '导入PDF到向量库'],
        ['POST', '/rag/ask', 'RAG问答'],
        ['POST', '/rag/ask_with_pdf', '一次性RAG（上传PDF+提问）'],
        ['POST', '/agent/analyze', '数据分析（上传CSV+自然语言）'],
        ['POST', '/vision/extract', '图片信息提取（上传图片+问题）'],
    ],
    '表3-4 原子能力端点'
))

story.extend(h2_section('3.5 全链路Trace设计'))

story.append(body(
    '每个请求生成唯一trace_id，记录完整的分阶段处理流程。TraceEvent包含stage（阶段名）、'
    'ok（是否成功）、ms（累计耗时）、duration_ms（阶段耗时）、meta（关键元数据）。'
    '错误自动分类为config_error/input_error/timeout/rate_limit/system_error，便于快速定位问题域。'
))

story.append(code_block(
    'Trace 数据结构示例:\n'
    '{\n'
    '  "trace_id": "t-abc123def4",\n'
    '  "name": "rag_ask",\n'
    '  "events": [\n'
    '    {"stage": "retrieval", "ok": true, "ms": 120, "duration_ms": 120},\n'
    '    {"stage": "generation", "ok": true, "ms": 1920, "duration_ms": 1800}\n'
    '  ],\n'
    '  "total_ms": 1920,\n'
    '  "ok": true\n'
    '}'
))

story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════
# 第4章 意图识别模块设计
# ═══════════════════════════════════════════════════════════════

story.extend(h1_section('第4章 意图识别模块设计'))

story.append(body('实现文件：backend/services/intent_service.py'))

story.extend(h2_section('4.1 设计思路'))

story.append(body(
    '意图识别模块的核心思想是让LLM先输出"可执行的JSON合同"，而不是直接自由回答。'
    '用户自然语言经过意图识别器处理，输出结构化JSON合同，然后由路由器分发到对应能力链路。'
))
story.append(body(
    '这一设计带来四个优势：可控（明确知道模型要做什么）、可观测（每一步都有trace）、'
    '可扩展（新增能力只需加一个intent分支）、可兜底（低置信度转人工或提示用户换问法）。'
))

story.extend(h2_section('4.2 意图枚举定义'))

story.append(body(
    '系统定义四种意图类型：rag_qa（知识库问答）、data_agent（数据分析Agent）、'
    'vision_extract（多模态提取）、general（普通闲聊/兜底）。'
    '使用Python Literal类型约束，确保LLM输出的意图值在允许范围内。'
))

story.extend(h2_section('4.3 结构化JSON合同格式'))

story.append(code_block(
    '意图识别输出的JSON合同:\n'
    '{\n'
    '  "intent": ["rag_qa"],\n'
    '  "slots": {\n'
    '    "query": "员工病假最多几天？",\n'
    '    "file_path": "?",\n'
    '    "image_path": "?"\n'
    '  },\n'
    '  "confidence": 0.88\n'
    '}'
))

story.extend(h2_section('4.4 Prompt模板设计'))

story.append(body(
    '意图识别的Prompt模板采用强约束+few-shot策略。System消息明确要求"只输出JSON，不要解释"。'
    'Few-shot示例覆盖数据分析、Vision、RAG三种典型场景，帮助模型理解意图判断规则。'
    'Prompt中定义了关键词匹配规则：图片类词汇指向vision_extract，统计/画图类指向data_agent，文档/PDF类指向rag_qa。'
))

story.extend(h2_section('4.5 路由分发机制'))

story.append(body(
    '路由器根据IntentResult进行分发决策。低置信度（<0.65）或intent为空时触发澄清追问。'
    '正常置信度下按意图列表顺序处理：rag_qa走RAG检索链路，data_agent走Data Agent，'
    'vision_extract走Vision提取链路，general走普通问答。支持多意图并发处理。'
))

story.extend(h2_section('4.6 低置信度兜底策略'))

story.append(body(
    '当置信度低于0.65的阈值或意图列表为空时，系统不硬路由到任何能力链路，'
    '而是触发澄清追问，告知用户可选的能力方向（查知识、做数据分析、识别图片）。'
    '这一兜底策略体现了"宁可问一句，不要乱答"的设计理念。'
))

story.extend(h2_section('4.7 级联优化方案（规划中）'))

story.append(body(
    '规划中的意图识别级联优化方案（详见docs/intent-cascade-design.md）采用三层级联架构：'
    'Layer 0为确定性快通道（闲聊/关键词规则/意图延续/Embedding匹配），零LLM调用；'
    'Layer 1为LLM轻量识别（qwen-turbo+last_intent上下文）；'
    'Layer 2为完整上下文精识别+澄清兜底。预期可减少50%以上LLM意图识别调用。'
))

story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════
# 第5章 RAG检索增强模块设计
# ═══════════════════════════════════════════════════════════════

story.extend(h1_section('第5章 RAG检索增强模块设计'))

story.append(body('实现文件：backend/services/rag_service.py'))

story.extend(h2_section('5.1 PDF文档加载与切分'))

story.append(body(
    'RAG模块使用PyMuPDFLoader加载PDF文档，通过RecursiveCharacterTextSplitter进行文本切分。'
    '分块大小chunk_size为800字符，重叠chunk_overlap为120字符以防止信息断裂。'
    '分隔符优先级从大到小：段落分隔、换行、句号、感叹号、问号、分号、空格。'
))

story.extend(h2_section('5.2 向量化与Chroma存储'))

story.append(body(
    '文本向量化使用DashScope的text-embedding-v2模型。向量库使用嵌入式ChromaDB，'
    '持久化到.chroma/目录。支持按collection名称分目录隔离存储，实现多文档库管理。'
))

story.extend(h2_section('5.3 相似度检索'))

story.append(body(
    '检索时从Chroma向量库中搜索与用户问题最相似的文档片段，默认返回top-4结果（可配置RETRIEVAL_K）。'
    '检索结果包含片段内容和元数据（来源文件、页码），供后续答案生成和引用溯源使用。'
))

story.extend(h2_section('5.4 带引用溯源的答案生成'))

story.append(body(
    '答案生成是RAG的核心环节。检索到的文档片段拼接为上下文，与用户问题和对话历史一起注入Prompt，'
    '要求LLM只根据文档内容回答、标注来源页码、不做编造。返回结果包含answer文本和citations引用列表。'
    '这一设计确保答案"有出处、可验证"，符合企业级知识库问答的需求。'
))

story.extend(h2_section('5.5 多文档Collection隔离'))

story.append(body(
    'RAG模块支持按collection名称隔离不同文档库，例如hr_docs（人事文档）、tech_docs（技术文档）、'
    'default（默认）。每个collection在.chroma/下对应独立子目录，便于管理和清理。'
))

story.extend(h2_section('5.6 一次性RAG'))

story.append(body(
    'ask_with_pdf方法提供一次性RAG能力：用户上传PDF并提问，系统临时加载、切分、向量化到内存中的Chroma实例，'
    '检索并生成答案后清理临时文件，不持久化到磁盘。适用于临时查阅场景，避免向量库膨胀。'
))

story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════
# 第6章 数据分析Agent模块设计
# ═══════════════════════════════════════════════════════════════

story.extend(h1_section('第6章 数据分析Agent模块设计'))

story.append(body('实现文件：backend/services/agent_service.py'))

story.extend(h2_section('6.1 DataFrame元信息构造'))

story.append(body(
    '数据分析Agent首先从用户上传的CSV构造DataFrame元信息，包括shape（行列数）、columns（列名列表）、'
    'dtypes（每列数据类型）、sample（随机5行样本）。这些元信息供LLM理解数据结构，'
    '让模型知道有哪些列、每列是什么类型，从而生成正确的Pandas代码。'
))

story.extend(h2_section('6.2 代码生成'))

story.append(body(
    '_generate_code()方法将DataFrame元信息和用户问题发送给qwen-max模型，生成Pandas代码。'
    'Prompt要求模型使用df变量代表DataFrame、用print()输出结果、支持matplotlib画图、只输出代码不解释。'
    '如果存在对话上下文，会额外注入上下文信息，使模型能理解多轮追问。'
))

story.extend(h2_section('6.3 代码执行与结果捕获'))

story.append(body(
    '_execute_code()方法通过exec执行LLM生成的代码。执行前重定向sys.stdout到StringIO，'
    '捕获所有print()输出。执行环境注入df（DataFrame）、pd（pandas）、np（numpy）变量。'
    '如果代码中使用matplotlib，自动注入plt变量并设置Agg非交互式后端。'
))

story.extend(h2_section('6.4 图表自动生成'))

story.append(body(
    '如果LLM生成的代码中包含matplotlib绘图指令，图表将保存为chart.png文件。'
    'analyze()方法在代码执行后检查chart.png是否存在，并将路径返回给调用方。'
    '前端检测到chart字段后自动展示图表。'
))

story.extend(h2_section('6.5 安全性分析'))

story.append(body(
    '当前Agent使用exec执行LLM生成的代码，存在任意代码执行的安全风险。'
    '生产环境建议替换为Docker沙箱（隔离执行环境）或RestrictedPython（Python子集限制）。'
    '代码注释中已明确标注这一安全注意事项。'
))

story.extend(table_with_caption(
    ['方案', '安全性', '复杂度', '推荐度'],
    [
        ['Docker沙箱', '高', '中', '推荐'],
        ['RestrictedPython', '较高', '低', '轻量方案'],
        ['子进程隔离', '中', '中', '可选'],
    ],
    '表6-1 沙箱化方案对比'
))

story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════
# 第7章 视觉信息提取模块设计
# ═══════════════════════════════════════════════════════════════

story.extend(h1_section('第7章 视觉信息提取模块设计'))

story.append(body('实现文件：backend/services/vision_service.py'))

story.extend(h2_section('7.1 Vision模型调用'))

story.append(body(
    '视觉提取模块使用通义千问qwen-vl-max多模态模型。调用时构造HumanMessage，'
    '包含文字指令（text）和图片路径（image），发送给Vision LLM进行识别。'
    '图片路径必须使用file://协议，这是通义千问Vision的硬性要求。'
))

story.extend(h2_section('7.2 结构化JSON输出'))

story.append(body(
    '模块要求Vision模型输出结构化JSON契约：summary（图片内容概述）、entities（识别出的实体列表）、'
    'answer（针对用户问题的答案）。JSON解析失败时降级为直接返回原始文本，保证系统鲁棒性。'
))

story.extend(h2_section('7.3 发票专项识别'))

story.append(body(
    'extract_invoice()方法为发票识别场景提供了专用接口，提取字段包括：发票抬头（title）、'
    '金额（amount）、税号（tax_id）、日期（date）、商品/服务列表（items）。'
    '使用专门的Prompt模板提高发票关键字段的识别准确率。'
))

story.extend(h2_section('7.4 交付物生成链路'))

story.append(body(
    'Vision模块设计了两阶段分离架构：第一阶段由Vision模型识图输出结构化JSON（contract），'
    '第二阶段由Writer模型将JSON转换为交付物（文案/报告）。这一分离的优点是出错时能精确定位'
    '是"没看懂图"还是"JSON解析失败"，便于问题排查。'
))

story.extend(h2_section('7.5 路径构造约定'))

story.append(body(
    '通义千问Vision要求图片路径使用file://协议。_build_image_path()方法自动将本地路径'
    '转换为file://绝对路径，确保跨平台兼容性。'
))

story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════
# 第8章 多轮对话记忆模块设计
# ═══════════════════════════════════════════════════════════════

story.extend(h1_section('第8章 多轮对话记忆模块设计'))

story.append(body(
    '实现文件：backend/services/memory_service.py、backend/memory_db.py、backend/models.py。'
    '详细设计文档见docs/memory-refactor-v2.md。'
))

story.extend(h2_section('8.1 重构背景'))

story.append(body(
    'v2.0之前的版本存在根本性问题：刷新即丢失、无上下文。消息存储在st.session_state纯内存中，'
    '页面刷新后完全清空。仅general_answer使用历史（硬编码10轮），RAG/Agent/Vision完全不感知上下文。'
    '数据模型为ad-hoc dict，无类型校验。后端API完全无状态，没有conversation_id概念。'
))

story.extend(table_with_caption(
    ['维度', 'v1.0', 'v2.0'],
    [
        ['存储', 'st.session_state纯内存', 'SQLite持久化'],
        ['覆盖范围', '仅general_answer用历史', 'RAG/Agent/Vision全覆盖'],
        ['上下文窗口', '硬编码10轮', 'Token感知动态裁剪'],
        ['数据模型', 'ad-hoc dict', 'Pydantic BaseModel'],
        ['记忆策略', '无', '摘要+裁剪两段式'],
    ],
    '表8-1 v1.0 vs v2.0 对比'
))

story.extend(h2_section('8.2 数据模型'))

story.append(body(
    'Conversation模型包含：id（UUID字符串）、title（对话标题）、messages（Message列表）、'
    'summary（LLM生成的对话摘要）、created_at、updated_at。'
    'Message模型包含：id、role（user/assistant/system）、content、intent（意图类型）、'
    'metadata（扩展元数据）、created_at。全部使用Pydantic BaseModel保证类型安全。'
))

story.extend(h2_section('8.3 SQLite数据库设计'))

story.append(body(
    '数据库包含两张表：conversations表存储对话基本信息（id、title、summary、时间戳），'
    'messages表存储具体消息（id、conversation_id、role、content、intent、metadata、时间戳）。'
    'messages表通过FOREIGN KEY关联conversations，设置ON DELETE CASCADE实现级联删除。'
    '建立了三个索引：消息按conversation_id查询、按created_at排序、对话按updated_at倒序。'
))

story.extend(h2_section('8.4 Token感知裁剪'))

story.append(body(
    '_trim_by_tokens()方法是记忆模块的核心算法。采用"从最新往最早遍历"的策略，'
    '逐条累加消息的token数（通过tiktoken精确计数，不可用时降级为字符数/2估算），'
    '当累计token超过预算时停止保留。兜底机制确保至少保留最后一对问答（user+assistant）。'
))
story.append(body(
    '记忆策略采用两段式设计：早期消息由LLM压缩为摘要（不超过200字），作为system message注入prompt前置；'
    '近期消息完整保留，通过Token感知裁剪控制上下文长度。全量历史持久化在SQLite中永不丢失。'
))

story.extend(h2_section('8.5 LLM对话摘要'))

story.append(body(
    '_generate_summary()方法取前60%的消息生成摘要，调用qwen-turbo（轻量、低成本）。'
    'Prompt要求只保留关键信息（用户问过什么、得到了什么答案、做了哪些决策），'
    '去掉无关的闲聊和问候语。LLM调用失败时降级为简单统计（"进行了N轮对话"）。'
))

story.extend(h2_section('8.6 上下文注入机制'))

story.append(body(
    'build_context()方法将摘要和最近对话格式化为统一的上下文文本，供RAG/Agent/Vision等能力注入使用。'
    '格式分为两段：[对话历史摘要]部分包含压缩后的早期对话关键信息，[最近对话]部分包含完整的最远消息。'
    '各能力的Prompt在生成时会自动注入此上下文，实现跨多轮追问。'
))

story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════
# 第9章 前端界面设计
# ═══════════════════════════════════════════════════════════════

story.extend(h1_section('第9章 前端界面设计'))

story.append(body('实现文件：frontend/app.py'))

story.extend(h2_section('9.1 页面布局'))

story.append(body(
    '前端采用Streamlit的wide布局模式，分为侧边栏和主区域两部分。侧边栏包含API配置、对话列表管理、'
    '文件上传三个功能面板。主区域包含标题栏、当前对话状态、历史消息渲染和聊天输入框。'
))

story.extend(h2_section('9.2 侧边栏对话管理'))

story.append(body(
    '侧边栏对话管理支持完整的CRUD操作：新建对话通过POST /conversation/create创建，'
    '切换对话通过GET /conversation/{id}加载消息历史，删除对话通过DELETE /conversation/{id}级联删除。'
    '当前活跃对话以蓝色高亮标记（蓝色圆点前缀），对话列表显示标题和消息数量。'
))

story.extend(h2_section('9.3 文件上传与智能路由'))

story.append(body(
    '支持三种文件类型上传：CSV（数据分析）、PDF（RAG问答）、图片（Vision提取）。'
    '上传状态实时显示在侧边栏。前端自行判断文件类型和意图匹配情况，智能路由到对应端点。'
))

story.extend(table_with_caption(
    ['条件', '调用端点'],
    [
        ['CSV已上传+intent=data_agent', 'POST /agent/analyze'],
        ['PDF已上传+intent=rag_qa', 'POST /rag/ask_with_pdf'],
        ['图片已上传+intent=vision_extract', 'POST /vision/extract'],
        ['其他情况', 'POST /chat（统一入口）'],
    ],
    '表9-1 前端智能路由策略'
))

story.extend(h2_section('9.4 多端点协同'))

story.append(body(
    'handle_user_input()方法实现完整的多端点协同流程：先调用意图识别API判断用户意图，'
    '然后根据意图类型和已上传文件类型决定调用的后端端点。每个端点调用都传递conversation_id，'
    '确保对话上下文的一致性。调用完成后自动刷新对话列表。'
))

story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════
# 第10章 配置管理与部署
# ═══════════════════════════════════════════════════════════════

story.extend(h1_section('第10章 配置管理与部署'))

story.append(body('实现文件：backend/config.py'))

story.extend(h2_section('10.1 环境变量驱动配置'))

story.append(body(
    'AppConfig类使用Python dataclass实现，所有配置项通过环境变量读取并提供默认值。'
    '采用单例模式（get_config()），确保全局配置一致。支持reload_config()热更新。'
    '配置项分为五大类：DashScope API配置、LLM模型配置、RAG参数配置、记忆模块配置、服务配置。'
))

story.extend(h2_section('10.2 模型配置'))

story.extend(table_with_caption(
    ['环境变量', '默认值', '用途'],
    [
        ['DASHSCOPE_API_KEY', '""', '必填，通义千问密钥'],
        ['LLM_MODEL', 'qwen-max', '主对话/RAG/Agent模型'],
        ['INTENT_MODEL', 'qwen-turbo', '意图识别（轻量省成本）'],
        ['VISION_MODEL', 'qwen-vl-max', '视觉模型'],
        ['EMBEDDING_MODEL', 'text-embedding-v2', '向量嵌入'],
    ],
    '表10-1 模型配置项'
))

story.extend(h2_section('10.3 RAG参数配置'))

story.extend(table_with_caption(
    ['环境变量', '默认值', '用途'],
    [
        ['CHROMA_PERSIST_DIR', '.chroma', '向量库根目录'],
        ['CHUNK_SIZE', '800', '分块大小'],
        ['CHUNK_OVERLAP', '120', '分块重叠'],
        ['RETRIEVAL_K', '4', '检索条数'],
    ],
    '表10-2 RAG参数配置'
))

story.extend(h2_section('10.4 记忆模块配置'))

story.extend(table_with_caption(
    ['环境变量', '默认值', '用途'],
    [
        ['MEMORY_DB_PATH', '.memory/conversations.db', 'SQLite路径'],
        ['MEMORY_MAX_TOKENS', '4000', '历史token上限'],
        ['MEMORY_MAX_TURNS', '20', '保留轮次上限'],
        ['MEMORY_SUMMARY_ENABLED', 'true', '启用自动摘要'],
        ['MEMORY_SUMMARY_MODEL', 'qwen-turbo', '摘要模型'],
        ['MEMORY_SUMMARY_MAX_CHARS', '200', '摘要最大字符数'],
    ],
    '表10-3 记忆模块配置'
))

story.extend(h2_section('10.5 启动方式'))

story.append(body(
    '后端启动：进入backend目录，执行uvicorn main:app --port 8000 --reload，'
    '注意需先配置DASHSCOPE_API_KEY环境变量或backend/.env文件。'
    '前端启动：进入frontend目录，执行streamlit run app.py。'
    '启动后前端界面访问http://localhost:8501，API文档访问http://localhost:8000/docs。'
))

story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════
# 第11章 调试与测试分析
# ═══════════════════════════════════════════════════════════════

story.extend(h1_section('第11章 调试与测试分析'))

story.append(body('实现文件：backend/trace.py'))

story.extend(h2_section('11.1 全链路Trace追踪'))

story.append(body(
    'Trace模块为每个请求生成唯一trace_id（格式t-{10位hex}），通过mark()方法记录各阶段事件。'
    '每个TraceEvent包含阶段名称（stage）、是否成功（ok）、累计耗时（ms）、阶段耗时（duration_ms）、'
    '关键元数据（meta）。所有API响应体都包含trace字段，便于线上排障。'
))

story.extend(h2_section('11.2 错误自动分类'))

story.append(body(
    'classify_error()函数根据异常字符串自动归类：config_error（API Key缺失/认证失败）、'
    'input_error（格式错误/JSON解析失败）、timeout（超时）、rate_limit（限流429）、'
    'system_error（其他系统错误）。错误分类帮助快速定位问题域，减少排查时间。'
))

story.extend(h2_section('11.3 性能指标'))

story.extend(table_with_caption(
    ['能力', '参考耗时', '主要瓶颈'],
    [
        ['意图识别', '<1秒', 'qwen-turbo推理'],
        ['RAG检索+生成', '<3秒', '向量检索+qwen-max生成'],
        ['数据分析', '<10秒', '代码生成+exec执行'],
        ['视觉提取', '<5秒', 'qwen-vl-max推理'],
        ['记忆裁剪', '毫秒级', 'SQLite查询+内存计算'],
    ],
    '表11-1 各能力性能指标'
))

story.extend(h2_section('11.4 常见问题排查'))

story.extend(table_with_caption(
    ['问题', '排查方向'],
    [
        ['意图识别错误', '检查trace.events中intent与confidence'],
        ['RAG答案不相关', '检查检索结果citations、调大RETRIEVAL_K'],
        ['Agent代码执行失败', '检查trace.events中execute_code错误信息'],
        ['Vision无结果', '检查图片路径、文件格式、API Key'],
        ['对话丢失', '检查.memory/conversations.db是否存在'],
    ],
    '表11-2 常见问题排查指南'
))

story.extend(h2_section('11.5 调优建议'))

story.append(body(
    'RAG调优：调节CHUNK_SIZE（更大=更多上下文，更小=更精确检索）和RETRIEVAL_K（更多=更全面，更少=更聚焦）。'
    '意图调优：调整CONFIDENCE_THRESHOLD（更高=更保守，更低=更激进）。'
    '记忆调优：调整MEMORY_MAX_TOKENS（更大=更多上下文但token成本更高）。'
    '模型调优：general场景用qwen-turbo替代qwen-max可节省成本。'
))

story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════
# 第12章 后续规划与演进方向
# ═══════════════════════════════════════════════════════════════

story.extend(h1_section('第12章 后续规划与演进方向'))

story.extend(h2_section('12.1 意图识别级联优化'))

story.append(body(
    '实现三层级联架构（详见docs/intent-cascade-design.md）：Layer 0确定性快通道（闲聊/关键词规则/意图延续/'
    'Embedding匹配）实现零LLM调用拦截高频意图；Layer 1用qwen-turbo带last_intent解决多轮指代；'
    'Layer 2仅在低置信时注入完整历史并触发澄清而非硬路由。每层带source标记和trace，形成观测调优闭环。'
))

story.extend(h2_section('12.2 Agent沙箱化改造'))

story.append(body(
    '将当前的exec直接执行改为Docker沙箱或RestrictedPython受控执行环境，'
    '消除任意代码执行的安全风险，使Agent能力满足生产环境安全要求。'
))

story.extend(h2_section('12.3 流式输出（SSE）'))

story.append(body(
    '为/chat端点增加Server-Sent Events支持，实现AI回答的逐字流式输出。'
    '前端使用增量渲染替代等待完整响应的用户体验优化。'
))

story.extend(h2_section('12.4 语义记忆检索'))

story.append(body(
    '在当前的conversation_id精确查询基础上，增加跨会话的向量化语义检索能力。'
    '将高重要性消息存入ChromaDB向量库，通过语义相似度匹配召回历史相关知识。'
    '引入LLM自动重要性评分，实现分层记忆：Working Memory到Episodic Memory到Semantic Memory。'
))

story.extend(h2_section('12.5 Docker容器化部署'))

story.append(body(
    '编写Dockerfile和docker-compose.yml，实现前后端一键容器化部署。'
    '统一环境变量管理，简化从开发到生产的部署流程。'
))

story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════
# 附录A 项目文件清单
# ═══════════════════════════════════════════════════════════════

story.extend(h1_section('附录A 项目文件清单'))

story.append(body('以下列出项目的核心文件及其职责说明：'))

story.extend(table_with_caption(
    ['路径', '状态', '说明'],
    [
        ['backend/main.py', '当前架构', 'API启动入口+全部端点+延迟初始化'],
        ['backend/config.py', '当前架构', 'AppConfig配置类（单例，环境变量驱动）'],
        ['backend/models.py', '当前架构', 'Pydantic数据模型'],
        ['backend/memory_db.py', '当前架构', 'SQLite DDL与连接工厂'],
        ['backend/trace.py', '当前架构', '全链路Trace模块'],
        ['backend/services/intent_service.py', '当前架构', '意图识别服务'],
        ['backend/services/rag_service.py', '当前架构', 'RAG检索增强服务'],
        ['backend/services/agent_service.py', '当前架构', '数据分析Agent服务'],
        ['backend/services/vision_service.py', '当前架构', '视觉信息提取服务'],
        ['backend/services/memory_service.py', '当前架构', '多轮对话记忆服务'],
        ['frontend/app.py', '当前架构', 'Streamlit前端'],
        ['chatbot.py', '历史参考', '早期单体版（勿改）'],
        ['main.py（根目录）', '历史参考', '教学版Capstone'],
        ['check_db.py', '工具脚本', 'SQLite调试工具'],
        ['docs/PROJECT_INDEX.md', '文档', '项目索引导航'],
        ['docs/memory-refactor-v2.md', '文档', 'v2.0记忆重构设计'],
        ['docs/intent-cascade-design.md', '文档', '意图级联优化方案'],
    ],
    '表A-1 项目文件清单',
    [AVAILABLE_WIDTH*0.40, AVAILABLE_WIDTH*0.15, AVAILABLE_WIDTH*0.45]
))

story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════
# 附录B 配置项速查表
# ═══════════════════════════════════════════════════════════════

story.extend(h1_section('附录B 配置项速查表'))

story.extend(table_with_caption(
    ['环境变量', '默认值', '用途'],
    [
        ['DASHSCOPE_API_KEY', '""', '必填，通义千问密钥'],
        ['LLM_MODEL', 'qwen-max', '主对话/RAG/Agent模型'],
        ['INTENT_MODEL', 'qwen-turbo', '意图识别模型'],
        ['VISION_MODEL', 'qwen-vl-max', '视觉模型'],
        ['EMBEDDING_MODEL', 'text-embedding-v2', '向量嵌入'],
        ['CHROMA_PERSIST_DIR', '.chroma', '向量库根目录'],
        ['CHUNK_SIZE', '800', 'RAG分块大小'],
        ['CHUNK_OVERLAP', '120', 'RAG分块重叠'],
        ['RETRIEVAL_K', '4', 'RAG检索条数'],
        ['MEMORY_DB_PATH', '.memory/conversations.db', 'SQLite路径'],
        ['MEMORY_MAX_TOKENS', '4000', '历史token上限'],
        ['MEMORY_MAX_TURNS', '20', '保留轮次上限'],
        ['MEMORY_SUMMARY_ENABLED', 'true', '启用自动摘要'],
        ['MEMORY_SUMMARY_MODEL', 'qwen-turbo', '摘要模型'],
        ['MEMORY_SUMMARY_MAX_CHARS', '200', '摘要最大字符数'],
        ['CONFIDENCE_THRESHOLD', '0.65', '意图低置信度阈值'],
        ['API_HOST', '0.0.0.0', '后端监听地址'],
        ['API_PORT', '8000', '后端端口'],
        ['ENV', 'development', '环境标识'],
    ],
    '表B-1 全部配置项'
))

story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════
# 附录C API端点速查表
# ═══════════════════════════════════════════════════════════════

story.extend(h1_section('附录C API端点速查表'))

story.extend(h2_section('C.1 对话记忆管理'))

story.extend(table_with_caption(
    ['方法', '路径', '说明'],
    [
        ['POST', '/conversation/create', '创建新对话'],
        ['GET', '/conversation/{id}', '获取完整对话'],
        ['GET', '/conversation/{id}/history', '获取裁剪后的历史'],
        ['POST', '/conversation/{id}/summarize', '手动生成摘要'],
        ['GET', '/conversations', '列举所有对话'],
        ['DELETE', '/conversation/{id}', '删除对话'],
        ['POST', '/chat', '统一对话入口'],
    ],
    '表C-1 对话记忆管理端点'
))

story.extend(h2_section('C.2 原子能力'))

story.extend(table_with_caption(
    ['方法', '路径', '说明'],
    [
        ['GET', '/health', '健康检查'],
        ['POST', '/intent/recognize', '意图识别'],
        ['POST', '/rag/ingest', '导入PDF'],
        ['POST', '/rag/ask', 'RAG问答'],
        ['POST', '/rag/ask_with_pdf', '一次性RAG'],
        ['POST', '/agent/analyze', '数据分析'],
        ['POST', '/vision/extract', '图片提取'],
    ],
    '表C-2 原子能力端点'
))

story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════
# 附录D 设计约定速查
# ═══════════════════════════════════════════════════════════════

story.extend(h1_section('附录D 设计约定速查'))

story.append(body(
    '以下是项目开发中必须遵守的核心设计约定，修改代码前务必了解：'
))

story.append(body(
    '1. "先结构化，再回答"——意图识别输出JSON合同，不做自由文本路由。所有路由、补槽、兜底都基于IntentResult。'
))
story.append(body(
    '2. 每个Service持有自己的LLM实例——IntentService/RagService/AgentService/VisionService在构造时创建LLM，'
    'API层Main.py中以延迟初始化的单例管理（get_xxx_service()）。'
))
story.append(body(
    '3. Trace必埋——每个阶段用trace.mark(stage, ok, meta)打点，出错用trace.set_error(e)。'
    '所有API返回体都带trace字段，用于排障。详见trace.py。'
))
story.append(body(
    '4. 记忆两段式——早期消息由LLM压缩为摘要作为上下文前置注入，近期消息完整保留通过Token感知裁剪。'
    '见memory_service.py的get_history()/build_context()/_generate_summary()。'
))
story.append(body(
    '5. Token感知裁剪——优先用tiktoken精确计数，未安装则降级为字符数//2。每个消息额外计4 token的role标记开销。'
))
story.append(body(
    '6. Agent用exec执行LLM生成的Pandas代码——有安全风险，生产环境应换沙箱（代码注释已标注）。'
))
story.append(body(
    '7. Vision需要file://本地路径——通义千问Vision的硬性要求，由_build_image_path()自动转换。'
))
story.append(body(
    '8. SQLite外键级联——删conversation连带删messages（memory_db.py，依赖PRAGMA foreign_keys=ON）。'
))

# ═══════════════════════════════════════════════════════════════
# Build
# ═══════════════════════════════════════════════════════════════

doc.multiBuild(story)
print("Body PDF generated: body.pdf")
