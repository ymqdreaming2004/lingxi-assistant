// generate_docx.js — 灵犀智助 项目设计报告 DOCX 生成脚本
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  PageBreak, Header, Footer, PageNumber, NumberFormat,
  AlignmentType, HeadingLevel, WidthType, BorderStyle, ShadingType,
  TableLayoutType, TableOfContents,
} = require("docx");
const fs = require("fs");
const path = require("path");

// ═══════════════════════════════════════════════════════
// 1. Palette — DM-1 Deep Cyan (tech/AI report)
// ═══════════════════════════════════════════════════════
const coverPalette = {
  "DM-1": {
    bg: "162235", primary: "FFFFFF", accent: "37DCF2",
    cover: { titleColor: "FFFFFF", subtitleColor: "B0B8C0", metaColor: "90989F", footerColor: "687078" },
    table: { headerBg: "1B6B7A", headerText: "FFFFFF", accentLine: "1B6B7A", innerLine: "C8DDE2", surface: "EDF3F5" },
  }
};
const P = coverPalette["DM-1"];
const c = (hex) => hex;

// ═══════════════════════════════════════════════════════
// 2. Helpers
// ═══════════════════════════════════════════════════════
function safeText(val, placeholder) {
  if (val === undefined || val === null || val === "" || String(val) === "NaN" || String(val) === "undefined") {
    return placeholder || "\u3010Please fill in\u3011";
  }
  return String(val);
}

const NB = { style: BorderStyle.NONE, size: 0 };
const allNoBorders = { top: NB, bottom: NB, left: NB, right: NB, insideHorizontal: NB, insideVertical: NB };
const noBorders = { top: NB, bottom: NB, left: NB, right: NB };

function splitTitleLines(title, charsPerLine) {
  if (title.length <= charsPerLine) return [title];
  const breakAfter = new Set([..."\uff0c\u3002\u3001\uff1b\uff1a\uff01\uff1f",..."\u7684\u4e0e\u548c\u53ca\u4e4b\u5728\u4e8e\u4e3a",..."-_\\/\u2014\u2013\u00b7",..." \t"]);
  const lines = [];
  let remaining = title;
  while (remaining.length > charsPerLine) {
    let breakAt = -1;
    for (let i = charsPerLine; i >= Math.floor(charsPerLine * 0.6); i--) {
      if (i < remaining.length && breakAfter.has(remaining[i - 1])) { breakAt = i; break; }
    }
    if (breakAt === -1) {
      const limit = Math.min(remaining.length, Math.ceil(charsPerLine * 1.3));
      for (let i = charsPerLine + 1; i < limit; i++) {
        if (breakAfter.has(remaining[i - 1])) { breakAt = i; break; }
      }
    }
    if (breakAt === -1) {
      breakAt = charsPerLine;
      const prevChar = remaining[breakAt - 1];
      const nextChar = remaining[breakAt];
      if (prevChar && nextChar && !breakAfter.has(prevChar) && !breakAfter.has(nextChar) &&
          /[\u4e00-\u9fff]/.test(prevChar) && /[\u4e00-\u9fff]/.test(nextChar)) {
        breakAt = breakAt - 1;
      }
    }
    lines.push(remaining.slice(0, breakAt).trim());
    remaining = remaining.slice(breakAt).trim();
  }
  if (remaining) lines.push(remaining);
  if (lines.length > 1 && lines[lines.length - 1].length <= 2) {
    const last = lines.pop();
    lines[lines.length - 1] += last;
  }
  return lines;
}

function calcTitleLayout(title, maxWidthTwips, preferredPt = 40, minPt = 24) {
  const charWidth = (pt) => pt * 20;
  const charsPerLine = (pt) => Math.floor(maxWidthTwips / charWidth(pt));
  let titlePt = preferredPt;
  let lines;
  while (titlePt >= minPt) {
    const cpl = charsPerLine(titlePt);
    if (cpl < 2) { titlePt -= 2; continue; }
    lines = splitTitleLines(title, cpl);
    if (lines.length <= 3) break;
    titlePt -= 2;
  }
  if (!lines || lines.length > 3) {
    lines = splitTitleLines(title, charsPerLine(minPt));
    titlePt = minPt;
  }
  return { titlePt, titleLines: lines };
}

function calcCoverSpacing(params) {
  const { titleLineCount = 1, titlePt = 36, hasSubtitle = false, hasEnglishLabel = false, metaLineCount = 0, fixedHeight = 800, pageHeight = 16838, marginTop = 0, marginBottom = 0 } = params;
  const SAFETY = 1200;
  const usableHeight = pageHeight - marginTop - marginBottom - SAFETY;
  const titleHeight = titleLineCount * (titlePt * 23 + 200);
  const subtitleHeight = hasSubtitle ? (12 * 23 + 600) : 0;
  const englishLabelHeight = hasEnglishLabel ? (9 * 23 + 600) : 0;
  const metaHeight = metaLineCount * (10 * 23 + 100);
  const implicitParaHeight = 3 * 300;
  const contentHeight = titleHeight + subtitleHeight + englishLabelHeight + metaHeight + fixedHeight + implicitParaHeight;
  const remainingSpace = usableHeight - contentHeight;
  const safeRemaining = Math.max(remainingSpace, 400);
  const topSpacing = Math.min(Math.floor(safeRemaining * 0.45), 4000);
  const bottomSpacing = Math.min(Math.floor(safeRemaining * 0.55), 3500);
  return { topSpacing, bottomSpacing };
}

// ═══════════════════════════════════════════════════════
// 3. Cover — Recipe R1
// ═══════════════════════════════════════════════════════
function buildCoverR1(config) {
  const CP = config.palette;
  const padL = 1200, padR = 800;
  const availableWidth = 11906 - padL - padR - 300;
  const { titlePt, titleLines } = calcTitleLayout(config.title, availableWidth, 40, 24);
  const titleSize = titlePt * 2;
  const spacing = calcCoverSpacing({
    titleLineCount: titleLines.length, titlePt,
    hasSubtitle: !!config.subtitle, hasEnglishLabel: !!config.englishLabel,
    metaLineCount: (config.metaLines || []).length, fixedHeight: 400,
  });
  const accentLeft = { style: BorderStyle.SINGLE, size: 8, color: CP.accent, space: 12 };
  const children = [];
  children.push(new Paragraph({ spacing: { before: spacing.topSpacing } }));
  if (config.englishLabel) {
    children.push(new Paragraph({
      indent: { left: padL, right: padR }, spacing: { after: 500 },
      border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: CP.accent, space: 8 } },
      children: [new TextRun({ text: config.englishLabel.split("").join("  "),
        size: 18, color: CP.accent, font: { ascii: "Calibri", eastAsia: "SimHei" }, characterSpacing: 40 })],
    }));
  }
  for (let i = 0; i < titleLines.length; i++) {
    children.push(new Paragraph({
      indent: { left: padL },
      spacing: { after: i < titleLines.length - 1 ? 100 : 300, line: Math.ceil(titlePt * 23), lineRule: "atLeast" },
      children: [new TextRun({ text: titleLines[i], size: titleSize, bold: true,
        color: CP.cover.titleColor, font: { eastAsia: "SimHei", ascii: "Arial" } })],
    }));
  }
  if (config.subtitle) {
    children.push(new Paragraph({
      indent: { left: padL }, spacing: { after: 800 },
      children: [new TextRun({ text: config.subtitle, size: 24, color: CP.cover.subtitleColor,
        font: { eastAsia: "Microsoft YaHei", ascii: "Arial" } })],
    }));
  }
  for (const line of (config.metaLines || [])) {
    children.push(new Paragraph({
      indent: { left: padL + 200 }, spacing: { after: 80 },
      border: { left: accentLeft },
      children: [new TextRun({ text: line, size: 24, color: CP.cover.metaColor,
        font: { eastAsia: "Microsoft YaHei", ascii: "Arial" } })],
    }));
  }
  children.push(new Paragraph({ spacing: { before: spacing.bottomSpacing } }));
  children.push(new Paragraph({
    indent: { left: padL, right: padR },
    border: { top: { style: BorderStyle.SINGLE, size: 2, color: CP.accent, space: 8 } },
    spacing: { before: 200 },
    children: [
      new TextRun({ text: config.footerLeft || "", size: 16, color: CP.cover.footerColor, font: { ascii: "Arial" } }),
      new TextRun({ text: "                                        " }),
      new TextRun({ text: config.footerRight || "", size: 16, color: CP.cover.footerColor, font: { ascii: "Arial" } }),
    ],
  }));
  return [new Table({
    width: { size: 100, type: WidthType.PERCENTAGE },
    layout: TableLayoutType.FIXED,
    borders: allNoBorders,
    rows: [new TableRow({
      height: { value: 16838, rule: "exact" },
      children: [new TableCell({
        shading: { type: ShadingType.CLEAR, fill: CP.bg }, borders: noBorders,
        children,
      })],
    })],
  })];
}

// ═══════════════════════════════════════════════════════
// 4. Content builders
// ═══════════════════════════════════════════════════════
function h1(text, pageBreakBefore = false) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_1,
    spacing: { before: pageBreakBefore ? 0 : 360, after: 200, line: 312 },
    pageBreakBefore: pageBreakBefore,
    children: [new TextRun({ text, bold: true, size: 32, color: "1B6B7A",
      font: { eastAsia: "SimHei", ascii: "Times New Roman" } })],
  });
}
function h2(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_2,
    spacing: { before: 280, after: 160, line: 312 },
    children: [new TextRun({ text, bold: true, size: 28, color: "000000",
      font: { eastAsia: "SimHei", ascii: "Times New Roman" } })],
  });
}
function h3(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_3,
    spacing: { before: 200, after: 120, line: 312 },
    children: [new TextRun({ text, bold: true, size: 26, color: "000000",
      font: { eastAsia: "SimHei", ascii: "Times New Roman" } })],
  });
}
function body(text) {
  return new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    indent: { firstLine: 480 },
    spacing: { line: 312, after: 80 },
    children: [new TextRun({ text, size: 24, color: "000000",
      font: { eastAsia: "SimSun", ascii: "Times New Roman" } })],
  });
}
function bullet(text) {
  return new Paragraph({
    indent: { left: 480 },
    spacing: { line: 312, after: 40 },
    children: [new TextRun({ text: "\u2022  " + text, size: 24, color: "000000",
      font: { eastAsia: "SimSun", ascii: "Times New Roman" } })],
  });
}

function buildTable(headers, rows, caption) {
  const t = P.table;
  const colPct = Math.floor(100 / headers.length);
  const headerCells = headers.map(h => new TableCell({
    shading: { type: ShadingType.CLEAR, fill: t.headerBg },
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    children: [new Paragraph({
      alignment: AlignmentType.CENTER,
      children: [new TextRun({ text: h, bold: true, size: 21, color: t.headerText,
        font: { eastAsia: "SimHei", ascii: "Times New Roman" } })],
    })],
  }));
  const dataRows = rows.map((row, idx) => new TableRow({
    cantSplit: true,
    children: row.map(cell => new TableCell({
      shading: idx % 2 === 0 ? undefined : { type: ShadingType.CLEAR, fill: t.surface },
      margins: { top: 50, bottom: 50, left: 100, right: 100 },
      children: [new Paragraph({
        children: [new TextRun({ text: String(cell), size: 21, color: "000000",
          font: { eastAsia: "SimSun", ascii: "Times New Roman" } })],
      })],
    })),
  }));
  const tbl = new Table({
    width: { size: 100, type: WidthType.PERCENTAGE },
    borders: {
      top: { style: BorderStyle.SINGLE, size: 2, color: t.accentLine },
      bottom: { style: BorderStyle.SINGLE, size: 2, color: t.accentLine },
      left: { style: BorderStyle.NONE }, right: { style: BorderStyle.NONE },
      insideHorizontal: { style: BorderStyle.SINGLE, size: 1, color: t.innerLine },
      insideVertical: { style: BorderStyle.NONE },
    },
    rows: [new TableRow({ tableHeader: true, cantSplit: true, children: headerCells }), ...dataRows],
  });
  const elements = [new Paragraph({ spacing: { before: 160 } })];
  elements.push(tbl);
  if (caption) {
    elements.push(new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 60, after: 160 },
      children: [new TextRun({ text: caption, size: 21, color: "666666",
        font: { eastAsia: "SimSun", ascii: "Times New Roman" } })],
    }));
  }
  return elements;
}

// ═══════════════════════════════════════════════════════
// 5. Chapter Content
// ═══════════════════════════════════════════════════════
function chapter1() {
  return [
    h1("\u7b2c1\u7ae0  \u7cfb\u7edf\u67b6\u6784\u8bbe\u8ba1"),
    h2("1.1 \u603b\u4f53\u67b6\u6784"),
    body("\u7075\u7280\u667a\u52a9\u91c7\u7528\u524d\u540e\u7aef\u5206\u79bb\u7684\u56db\u5c42\u67b6\u6784\uff1a\u524d\u7aef\u5c42\uff08Streamlit\uff09\u8d1f\u8d23UI\u4ea4\u4e92\uff0cAPI\u5c42\uff08FastAPI\uff09\u63d0\u4f9bRESTful\u7aef\u70b9\uff0cService\u5c42\u5c01\u88c5\u4e1a\u52a1\u903b\u8f91\uff0c\u57fa\u7840\u8bbe\u65bd\u5c42\u63d0\u4f9b\u901a\u4e49\u5343\u95ee\u3001Chroma\u5411\u91cf\u5e93\u3001SQLite\u5bf9\u8bdd\u5e93\u7b49\u5e95\u5c42\u80fd\u529b\u3002\u5404\u5c42\u804c\u8d23\u660e\u786e\u3001\u4f9d\u8d56\u5355\u5411\uff0c\u4fbf\u4e8e\u72ec\u7acb\u5f00\u53d1\u548c\u6d4b\u8bd5\u3002"),
    body("\u524d\u7aef\u5c42\u8d1f\u8d23\u4fa7\u8fb9\u680f\u5bf9\u8bdd\u7ba1\u7406\u3001\u804a\u5929\u6e32\u67d3\u3001\u6587\u4ef6\u4e0a\u4f20\u548c\u591a\u7aef\u70b9\u8c03\u7528\u3002API\u5c42\u8d1f\u8d23/chat\u7edf\u4e00\u5165\u53e3\u3001\u5bf9\u8bddCRUD\u548c\u539f\u5b50\u80fd\u529b\u7aef\u70b9\u3002Service\u5c42\u5c01\u88c5IntentService\uff08\u610f\u56fe\u8bc6\u522b\uff09\u3001RagService\uff08RAG\u95ee\u7b54\uff09\u3001AgentService\uff08\u6570\u636e\u5206\u6790\uff09\u3001VisionService\uff08\u89c6\u89c9\u63d0\u53d6\uff09\u548cMemoryService\uff08\u5bf9\u8bdd\u8bb0\u5fc6\uff09\u3002\u57fa\u7840\u8bbe\u65bd\u5c42\u63d0\u4f9b\u901a\u4e49\u5343\u95eeLLM/Embedding/Vision\u3001Chroma\u5411\u91cf\u5e93\u3001SQLite\u5bf9\u8bdd\u5e93\u548cTrace\u8ffd\u8e2a\u7b49\u5e95\u5c42\u80fd\u529b\u3002"),
    h2("1.2 \u5206\u5c42\u8bbe\u8ba1"),
    ...buildTable(
      ["\u5c42", "\u6587\u4ef6", "\u804c\u8d23"],
      [
        ["\u524d\u7aef\u5c42", "frontend/app.py", "Streamlit UI\uff1a\u5bf9\u8bdd\u7ba1\u7406\u3001\u804a\u5929\u6e32\u67d3\u3001\u6587\u4ef6\u4e0a\u4f20"],
        ["API\u5c42", "backend/main.py", "FastAPI\u7aef\u70b9\uff1a/chat\u7edf\u4e00\u5165\u53e3+\u5bf9\u8bddCRUD+\u539f\u5b50\u80fd\u529b"],
        ["Service\u5c42", "backend/services/*.py", "\u610f\u56fe\u8bc6\u522b/RAG/Agent/Vision/Memory\u670d\u52a1"],
        ["\u6570\u636e\u5c42", "backend/models.py", "Pydantic\u6570\u636e\u6a21\u578b\uff1aConversation/Message"],
        ["\u6301\u4e45\u5c42", "backend/memory_db.py", "SQLite DDL+\u8fde\u63a5\u5de5\u5382"],
        ["\u914d\u7f6e\u5c42", "backend/config.py", "AppConfig\u5355\u4f8b\uff0c\u5168\u90e8\u73af\u5883\u53d8\u91cf\u9a71\u52a8"],
        ["\u53ef\u89c2\u6d4b\u5c42", "backend/trace.py", "\u5168\u94fe\u8defTrace\uff1atrace_id+\u5206\u9636\u6bb5\u8017\u65f6+\u9519\u8bef\u5206\u7c7b"],
      ],
      "\u88681-1 \u5206\u5c42\u8bbe\u8ba1"
    ),
    h2("1.3 \u6838\u5fc3\u6570\u636e\u6d41"),
    body("\u4ee5\u7edf\u4e00\u5165\u53e3POST /chat\u4e3a\u4f8b\uff1a\u7b2c\u4e00\u6b65\uff0c\u65e0conversation_id\u65f6MemoryService\u81ea\u52a8\u521b\u5efa\u65b0\u5bf9\u8bdd\u3002\u7b2c\u4e8c\u6b65\uff0c\u7528\u6237\u6d88\u606f\u5199\u5165SQLite\u3002\u7b2c\u4e09\u6b65\uff0cIntentService\u8fdb\u884c\u610f\u56fe\u8bc6\u522b\uff0c\u8fd4\u56de\u7ed3\u6784\u5316JSON\u5408\u540c\u3002\u7b2c\u56db\u6b65\uff0cMemoryService.build_context()\u62fc\u51fa\u201c\u6458\u8981+\u6700\u8fd1N\u8f6e\u201d\u7684\u4e0a\u4e0b\u6587\u6587\u672c\u3002\u7b2c\u4e94\u6b65\uff0c\u6309\u610f\u56fe\u8def\u7531\u5230\u5bf9\u5e94\u80fd\u529b\uff08RAG/Agent/Vision/General\uff09\u3002\u7b2c\u516d\u6b65\uff0c\u52a9\u624b\u56de\u590d\u5199\u5165SQLite\u3002\u7b2c\u4e03\u6b65\uff0c\u68c0\u67e5\u662f\u5426\u9700\u8981\u81ea\u52a8\u6458\u8981\u3002\u7b2c\u516b\u6b65\uff0c\u8fd4\u56deChatResponse\u3002"),
    h2("1.4 API\u63a5\u53e3\u8bbe\u8ba1"),
    h3("1.4.1 \u7edf\u4e00\u5bf9\u8bdd\u5165\u53e3"),
    ...buildTable(
      ["\u65b9\u6cd5", "\u8def\u5f84", "\u8bf4\u660e"],
      [["POST", "/chat", "\u7edf\u4e00\u5bf9\u8bdd\u5165\u53e3\uff08\u610f\u56fe\u8bc6\u522b+\u8def\u7531+\u8bb0\u5fc6\uff09"]],
      "\u88681-2 \u7edf\u4e00\u5bf9\u8bdd\u5165\u53e3"
    ),
    h3("1.4.2 \u5bf9\u8bdd\u8bb0\u5fc6\u7ba1\u7406\u7aef\u70b9"),
    ...buildTable(
      ["\u65b9\u6cd5", "\u8def\u5f84", "\u8bf4\u660e"],
      [
        ["POST", "/conversation/create", "\u521b\u5efa\u65b0\u5bf9\u8bdd"],
        ["GET", "/conversation/{id}", "\u83b7\u53d6\u5b8c\u6574\u5bf9\u8bdd"],
        ["GET", "/conversation/{id}/history", "\u83b7\u53d6\u88c1\u526a\u540e\u7684\u5386\u53f2"],
        ["POST", "/conversation/{id}/summarize", "\u624b\u52a8\u751f\u6210\u6458\u8981"],
        ["GET", "/conversations", "\u5217\u4e3e\u6240\u6709\u5bf9\u8bdd"],
        ["DELETE", "/conversation/{id}", "\u5220\u9664\u5bf9\u8bdd"],
      ],
      "\u88681-3 \u5bf9\u8bdd\u8bb0\u5fc6\u7ba1\u7406\u7aef\u70b9"
    ),
    h3("1.4.3 \u539f\u5b50\u80fd\u529b\u7aef\u70b9"),
    ...buildTable(
      ["\u65b9\u6cd5", "\u8def\u5f84", "\u8bf4\u660e"],
      [
        ["GET", "/health", "\u5065\u5eb7\u68c0\u67e5"],
        ["POST", "/intent/recognize", "\u610f\u56fe\u8bc6\u522b"],
        ["POST", "/rag/ingest", "\u5bfc\u5165PDF\u5230\u5411\u91cf\u5e93"],
        ["POST", "/rag/ask", "RAG\u95ee\u7b54"],
        ["POST", "/rag/ask_with_pdf", "\u4e00\u6b21\u6027RAG"],
        ["POST", "/agent/analyze", "\u6570\u636e\u5206\u6790"],
        ["POST", "/vision/extract", "\u56fe\u7247\u63d0\u53d6"],
      ],
      "\u88681-4 \u539f\u5b50\u80fd\u529b\u7aef\u70b9"
    ),
    h2("1.5 \u5168\u94fe\u8defTrace\u8bbe\u8ba1"),
    body("\u6bcf\u4e2a\u8bf7\u6c42\u751f\u6210\u552f\u4e00trace_id\uff0c\u8bb0\u5f55\u5b8c\u6574\u7684\u5206\u9636\u6bb5\u5904\u7406\u6d41\u7a0b\u3002TraceEvent\u5305\u542bstage\uff08\u9636\u6bb5\u540d\uff09\u3001ok\uff08\u662f\u5426\u6210\u529f\uff09\u3001ms\uff08\u7d2f\u8ba1\u8017\u65f6\uff09\u3001duration_ms\uff08\u9636\u6bb5\u8017\u65f6\uff09\u3001meta\uff08\u5173\u952e\u5143\u6570\u636e\uff09\u3002\u9519\u8bef\u81ea\u52a8\u5206\u7c7b\u4e3aconfig_error/input_error/timeout/rate_limit/system_error\uff0c\u4fbf\u4e8e\u5feb\u901f\u5b9a\u4f4d\u95ee\u9898\u57df\u3002"),
  ];
}

function chapter2() {
  return [
    h1("\u7b2c2\u7ae0  \u6574\u4f53\u65b9\u6848\u9009\u62e9", true),
    h2("2.1 \u67b6\u6784\u6a21\u5f0f\u9009\u578b"),
    body("\u9879\u76ee\u7ecf\u5386\u4e86\u4ece\u5355\u4f53Streamlit\u5230\u524d\u540e\u7aef\u5206\u79bb\u7684\u67b6\u6784\u6f14\u8fdb\u3002\u65e9\u671f\u7248\u672cchatbot.py\u5c06\u6240\u6709\u80fd\u529b\uff08\u610f\u56fe\u8bc6\u522b\u3001RAG\u3001Agent\u3001Vision\uff09\u8026\u5408\u5728\u4e00\u4e2a\u6587\u4ef6\u4e2d\uff0c\u867d\u4fbf\u4e8e\u5feb\u901f\u539f\u578b\u9a8c\u8bc1\uff0c\u4f46\u5b58\u5728\u4e0d\u6613\u6269\u5c55\u3001\u65e0API\u590d\u7528\u3001\u524d\u540e\u7aef\u8026\u5408\u7b49\u95ee\u9898\uff0c\u5df2\u5e9f\u5f03\u3002\u5f53\u524d\u67b6\u6784\u91c7\u7528\u524d\u540e\u7aef\u5206\u79bb\u6a21\u5f0f\uff1a\u540e\u7aefFastAPI\u63d0\u4f9bRESTful API\uff0c\u524d\u7aefStreamlit\u8d1f\u8d23UI\u4ea4\u4e92\u3002\u8fd9\u4e00\u9009\u578b\u7684\u4f18\u52bf\u5728\u4e8e\u524d\u7aef\u53ef\u72ec\u7acb\u6f14\u8fdb\u3001API\u53ef\u4f9b\u7b2c\u4e09\u65b9\u8c03\u7528\u3001\u5404\u5c42\u53ef\u72ec\u7acb\u6d4b\u8bd5\u3002"),
    ...buildTable(
      ["\u65b9\u6848", "\u4f18\u70b9", "\u7f3a\u70b9", "\u7ed3\u8bba"],
      [
        ["\u5355\u4f53Streamlit", "\u5feb\u901f\u539f\u578b\u3001\u4e00\u4e2a\u6587\u4ef6\u641e\u5b9a", "\u4e0d\u6613\u6269\u5c55\u3001\u65e0API\u590d\u7528", "\u5df2\u5e9f\u5f03"],
        ["\u524d\u540e\u7aef\u5206\u79bb", "\u72ec\u7acb\u6f14\u8fdb\u3001API\u590d\u7528\u3001\u72ec\u7acb\u6d4b\u8bd5", "\u589e\u52a0\u90e8\u7f72\u590d\u6742\u5ea6", "\u5f53\u524d\u65b9\u6848"],
      ],
      "\u88682-1 \u67b6\u6784\u65b9\u6848\u5bf9\u6bd4"
    ),
    h2("2.2 \u6280\u672f\u6808\u9009\u578b"),
    body("\u540e\u7aef\u9009\u7528FastAPI\u4f5c\u4e3aWeb\u6846\u67b6\uff0c\u539f\u56e0\u5305\u62ec\uff1a\u9ad8\u6027\u80fd\u5f02\u6b65\u3001\u539f\u751fPydantic\u6570\u636e\u6821\u9a8c\u3001\u81ea\u52a8\u751f\u6210Swagger\u6587\u6863\u3002\u76f8\u6bd4Flask\uff08\u540c\u6b65\u3001\u65e0\u81ea\u52a8\u6587\u6863\uff09\u548cDjango\uff08\u8fc7\u91cd\uff09\uff0cFastAPI\u66f4\u9002\u5408AI\u5fae\u670d\u52a1\u573a\u666f\u3002\u524d\u7aef\u9009\u7528Streamlit\uff0c\u539f\u56e0\uff1aPython\u539f\u751fWeb UI\uff0c\u65e0\u9700\u7f16\u5199HTML/CSS/JS\uff0c\u9002\u5408AI\u6570\u636e\u5e94\u7528\u5feb\u901f\u5f00\u53d1\u3002AI\u6846\u67b6\u9009\u7528LangChain\uff0c\u63d0\u4f9bChatModel\u3001VectorStore\u3001PromptTemplate\u7b49\u6807\u51c6\u62bd\u8c61\u3002\u5927\u6a21\u578b\u5e73\u53f0\u9009\u7528\u963f\u91cc\u4e91DashScope\uff08\u901a\u4e49\u5343\u95ee\uff09\uff0c\u6a21\u578b\u79cd\u7c7b\u9f50\u5168\u3001\u4e2d\u6587\u80fd\u529b\u5f3a\u3002\u5411\u91cf\u6570\u636e\u5e93\u9009\u7528ChromaDB\uff0c\u5d4c\u5165\u5f0f\u8fd0\u884c\u3001\u96f6\u5916\u90e8\u4f9d\u8d56\u3002\u5bf9\u8bdd\u5b58\u50a8\u9009\u7528SQLite\uff0cPython\u5185\u7f6e\u6a21\u5757\u3001\u96f6\u8fd0\u7ef4\u3002"),
    h2("2.3 \u6a21\u578b\u9009\u62e9\u7b56\u7565"),
    ...buildTable(
      ["\u7528\u9014", "\u6a21\u578b", "\u9009\u62e9\u7406\u7531"],
      [
        ["\u610f\u56fe\u8bc6\u522b", "qwen-turbo", "\u8f7b\u91cf\u3001\u901f\u5ea6\u5feb\uff08<1s\uff09\u3001\u6210\u672c\u4f4e"],
        ["\u4e3b\u5bf9\u8bdd/RAG/Agent", "qwen-max", "\u63a8\u7406\u80fd\u529b\u6700\u5f3a\uff0c\u4ee3\u7801\u751f\u6210\u8d28\u91cf\u9ad8"],
        ["\u89c6\u89c9\u8bc6\u522b", "qwen-vl-max", "\u591a\u6a21\u6001\u89c6\u89c9\u4e13\u7528"],
        ["\u5411\u91cf\u5d4c\u5165", "text-embedding-v2", "DashScope\u5185\u7f6e\uff0c\u4e0eLLM\u540c\u5e73\u53f0"],
        ["\u5bf9\u8bdd\u6458\u8981", "qwen-turbo", "\u6458\u8981\u4efb\u52a1\u8f7b\u91cf\u5373\u53ef\uff0c\u8282\u7701\u6210\u672c"],
      ],
      "\u88682-2 \u6a21\u578b\u9009\u62e9\u7b56\u7565"
    ),
    h2("2.4 \u5173\u952e\u53d6\u820d"),
    ...buildTable(
      ["\u51b3\u7b56\u70b9", "\u9009\u62e9", "\u7406\u7531"],
      [
        ["Agent\u4ee3\u7801\u6267\u884c", "exec\u76f4\u63a5\u6267\u884c", "\u5f53\u524d\u9636\u6bb5\u5feb\u901f\u9a8c\u8bc1\uff0c\u751f\u4ea7\u9700\u6362\u6c99\u7bb1"],
        ["\u8bb0\u5fc6\u5b58\u50a8", "SQLite\u5355\u673a", "\u5f53\u524d\u9636\u6bb5\u96f6\u4f9d\u8d56\uff0c\u751f\u4ea7\u53ef\u6362Redis+PG"],
        ["\u524d\u7aef\u8def\u7531", "\u524d\u7aef\u5224\u65ad\u6587\u4ef6\u7c7b\u578b+\u4e13\u7528\u7aef\u70b9", "\u964d\u4f4e/chat\u7aef\u70b9\u7684\u6587\u4ef6\u4f20\u8f93\u590d\u6742\u5ea6"],
        ["\u6458\u8981\u7b56\u7565", "\u524d60%\u6d88\u606fLLM\u538b\u7f29", "\u4fdd\u7559\u6700\u8fd1\u5b8c\u6574\u5bf9\u8bdd+\u8282\u7701token"],
      ],
      "\u88682-3 \u5173\u952e\u51b3\u7b56\u4e0e\u53d6\u820d"
    ),
  ];
}

function chapter3() {
  return [
    h1("\u7b2c3\u7ae0  \u5404\u4e2a\u5c42\u7ea7\u8bbe\u8ba1", true),
    h2("3.1 \u610f\u56fe\u8bc6\u522b\u6a21\u5757"),
    body("\u610f\u56fe\u8bc6\u522b\u6a21\u5757\u7684\u6838\u5fc3\u601d\u60f3\u662f\u8ba9LLM\u5148\u8f93\u51fa\u201c\u53ef\u6267\u884c\u7684JSON\u5408\u540c\u201d\uff0c\u800c\u4e0d\u662f\u76f4\u63a5\u81ea\u7531\u56de\u7b54\u3002\u7528\u6237\u81ea\u7136\u8bed\u8a00\u7ecf\u8fc7\u610f\u56fe\u8bc6\u522b\u5668\u5904\u7406\uff0c\u8f93\u51fa\u7ed3\u6784\u5316JSON\u5408\u540c\uff0c\u7136\u540e\u7531\u8def\u7531\u5668\u5206\u53d1\u5230\u5bf9\u5e94\u80fd\u529b\u94fe\u8def\u3002\u7cfb\u7edf\u5b9a\u4e49\u56db\u79cd\u610f\u56fe\u7c7b\u578b\uff1arag_qa\uff08\u77e5\u8bc6\u5e93\u95ee\u7b54\uff09\u3001data_agent\uff08\u6570\u636e\u5206\u6790\uff09\u3001vision_extract\uff08\u591a\u6a21\u6001\u63d0\u53d6\uff09\u3001general\uff08\u666e\u901a\u95f2\u804a/\u515c\u5e95\uff09\u3002\u4f7f\u7528Python Literal\u7c7b\u578b\u7ea6\u675f\uff0c\u786e\u4fddLLM\u8f93\u51fa\u7684\u610f\u56fe\u503c\u5728\u5141\u8bb8\u8303\u56f4\u5185\u3002"),
    body("\u610f\u56fe\u8bc6\u522b\u7684Prompt\u6a21\u677f\u91c7\u7528\u5f3a\u7ea6\u675f+few-shot\u7b56\u7565\u3002System\u6d88\u606f\u660e\u786e\u8981\u6c42\u201c\u53ea\u8f93\u51faJSON\uff0c\u4e0d\u8981\u89e3\u91ca\u201d\u3002Few-shot\u793a\u4f8b\u8986\u76d6\u6570\u636e\u5206\u6790\u3001Vision\u3001RAG\u4e09\u79cd\u5178\u578b\u573a\u666f\u3002Prompt\u4e2d\u5b9a\u4e49\u4e86\u5173\u952e\u8bcd\u5339\u914d\u89c4\u5219\uff1a\u56fe\u7247\u7c7b\u8bcd\u6c47\u6307\u5411vision_extract\uff0c\u7edf\u8ba1/\u753b\u56fe\u7c7b\u6307\u5411data_agent\uff0c\u6587\u6863/PDF\u7c7b\u6307\u5411rag_qa\u3002\u4f4e\u7f6e\u4fe1\u5ea6\uff08<0.65\uff09\u65f6\u89e6\u53d1\u6f84\u6e05\u8ffd\u95ee\uff0c\u544a\u77e5\u7528\u6237\u53ef\u9009\u7684\u80fd\u529b\u65b9\u5411\uff0c\u4f53\u73b0\u201c\u5b81\u53ef\u95ee\u4e00\u53e5\uff0c\u4e0d\u8981\u4e71\u7b54\u201d\u7684\u7406\u5ff5\u3002"),
    h2("3.2 RAG\u68c0\u7d22\u589e\u5f3a\u6a21\u5757"),
    body("RAG\u6a21\u5757\u4f7f\u7528PyMuPDFLoader\u52a0\u8f7dPDF\u6587\u6863\uff0c\u901a\u8fc7RecursiveCharacterTextSplitter\u8fdb\u884c\u6587\u672c\u5207\u5206\u3002\u5206\u5757\u5927\u5c0fchunk_size\u4e3a800\u5b57\u7b26\uff0c\u91cd\u53e0chunk_overlap\u4e3a120\u5b57\u7b26\u4ee5\u9632\u6b62\u4fe1\u606f\u65ad\u88c2\u3002\u6587\u672c\u5411\u91cf\u5316\u4f7f\u7528DashScope\u7684text-embedding-v2\u6a21\u578b\uff0c\u5411\u91cf\u5e93\u4f7f\u7528\u5d4c\u5165\u5f0fChromaDB\uff0c\u6301\u4e45\u5316\u5230.chroma/\u76ee\u5f55\uff0c\u652f\u6301\u6309collection\u540d\u79f0\u5206\u76ee\u5f55\u9694\u79bb\u5b58\u50a8\u3002"),
    body("\u68c0\u7d22\u65f6\u4eceChroma\u5411\u91cf\u5e93\u4e2d\u641c\u7d22\u4e0e\u7528\u6237\u95ee\u9898\u6700\u76f8\u4f3c\u7684\u6587\u6863\u7247\u6bb5\uff0c\u9ed8\u8ba4\u8fd4\u56detop-4\u7ed3\u679c\u3002\u7b54\u6848\u751f\u6210\u65f6\uff0c\u68c0\u7d22\u5230\u7684\u6587\u6863\u7247\u6bb5\u62fc\u63a5\u4e3a\u4e0a\u4e0b\u6587\uff0c\u4e0e\u7528\u6237\u95ee\u9898\u548c\u5bf9\u8bdd\u5386\u53f2\u4e00\u8d77\u6ce8\u5165Prompt\uff0c\u8981\u6c42LLM\u53ea\u6839\u636e\u6587\u6863\u5185\u5bb9\u56de\u7b54\u3001\u6807\u6ce8\u6765\u6e90\u9875\u7801\u3001\u4e0d\u505a\u7f16\u9020\u3002\u8fd4\u56de\u7ed3\u679c\u5305\u542banswer\u6587\u672c\u548ccitations\u5f15\u7528\u5217\u8868\uff0c\u786e\u4fdd\u7b54\u6848\u201c\u6709\u51fa\u5904\u3001\u53ef\u9a8c\u8bc1\u201d\u3002"),
    h2("3.3 \u6570\u636e\u5206\u6790Agent\u6a21\u5757"),
    body("\u6570\u636e\u5206\u6790Agent\u9996\u5148\u4ece\u7528\u6237\u4e0a\u4f20\u7684CSV\u6784\u9020DataFrame\u5143\u4fe1\u606f\uff08shape\u3001columns\u3001dtypes\u3001sample\uff09\uff0c\u5c06\u5143\u4fe1\u606f\u548c\u7528\u6237\u95ee\u9898\u53d1\u9001\u7ed9qwen-max\u6a21\u578b\u751f\u6210Pandas\u4ee3\u7801\u3002\u4ee3\u7801\u901a\u8fc7exec\u6267\u884c\uff0c\u6267\u884c\u524d\u91cd\u5b9a\u5411sys.stdout\u5230StringIO\u6355\u83b7\u6240\u6709print()\u8f93\u51fa\u3002\u5982\u679c\u4ee3\u7801\u4e2d\u4f7f\u7528matplotlib\uff0c\u81ea\u52a8\u6ce8\u5165plt\u53d8\u91cf\u5e76\u8bbe\u7f6eAgg\u975e\u4ea4\u4e92\u5f0f\u540e\u7aef\uff0c\u56fe\u8868\u4fdd\u5b58\u4e3achart.png\u3002\u5f53\u524d\u4f7f\u7528exec\u6267\u884cLLM\u751f\u6210\u7684\u4ee3\u7801\u5b58\u5728\u5b89\u5168\u98ce\u9669\uff0c\u751f\u4ea7\u73af\u5883\u5efa\u8bae\u66ff\u6362\u4e3aDocker\u6c99\u7bb1\u6216RestrictedPython\u3002"),
    h2("3.4 \u89c6\u89c9\u63d0\u53d6\u6a21\u5757"),
    body("\u89c6\u89c9\u63d0\u53d6\u6a21\u5757\u4f7f\u7528\u901a\u4e49\u5343\u95eeqwen-vl-max\u591a\u6a21\u6001\u6a21\u578b\u3002\u8c03\u7528\u65f6\u6784\u9020HumanMessage\uff0c\u5305\u542b\u6587\u5b57\u6307\u4ee4\u548c\u56fe\u7247\u8def\u5f84\uff08\u5fc5\u987b\u4f7f\u7528file://\u534f\u8bae\uff09\u3002\u6a21\u5757\u8981\u6c42Vision\u6a21\u578b\u8f93\u51fa\u7ed3\u6784\u5316JSON\u5951\u7ea6\uff1asummary\uff08\u56fe\u7247\u5185\u5bb9\u6982\u8ff0\uff09\u3001entities\uff08\u8bc6\u522b\u51fa\u7684\u5b9e\u4f53\u5217\u8868\uff09\u3001answer\uff08\u9488\u5bf9\u7528\u6237\u95ee\u9898\u7684\u7b54\u6848\uff09\u3002JSON\u89e3\u6790\u5931\u8d25\u65f6\u964d\u7ea7\u4e3a\u76f4\u63a5\u8fd4\u56de\u539f\u59cb\u6587\u672c\uff0c\u4fdd\u8bc1\u7cfb\u7edf\u9c81\u68d2\u6027\u3002extract_invoice()\u65b9\u6cd5\u4e3a\u53d1\u7968\u8bc6\u522b\u573a\u666f\u63d0\u4f9b\u4e86\u4e13\u7528\u63a5\u53e3\uff0c\u63d0\u53d6\u53d1\u7968\u62ac\u5934\u3001\u91d1\u989d\u3001\u7a0e\u53f7\u3001\u65e5\u671f\u3002"),
    h2("3.5 \u591a\u8f6e\u5bf9\u8bdd\u8bb0\u5fc6\u6a21\u5757"),
    body("v2.0\u7248\u672c\u5f15\u5165\u4e86\u5b8c\u6574\u7684\u591a\u8f6e\u5bf9\u8bdd\u8bb0\u5fc6\u7ba1\u7406\u80fd\u529b\u3002\u5b58\u50a8\u65b9\u9762\uff0c\u4ecest.session_state\u7eaf\u5185\u5b58\u5347\u7ea7\u4e3aSQLite\u6301\u4e45\u5316\uff0c\u89e3\u51b3\u4e86\u201c\u5237\u65b0\u5373\u4e22\u5931\u201d\u7684\u95ee\u9898\u3002\u6570\u636e\u6a21\u578b\u65b9\u9762\uff0c\u4ecead-hoc dict\u5347\u7ea7\u4e3aPydantic BaseModel\uff0c\u63d0\u4f9b\u7c7b\u578b\u5b89\u5168\u3002\u8986\u76d6\u8303\u56f4\u65b9\u9762\uff0c\u4ece\u4ec5general_answer\u4f7f\u7528\u5386\u53f2\u6269\u5c55\u5230RAG/Agent/Vision\u5168\u8986\u76d6\u3002"),
    body("\u6570\u636e\u5e93\u5305\u542b\u4e24\u5f20\u8868\uff1aconversations\u8868\u5b58\u50a8\u5bf9\u8bdd\u57fa\u672c\u4fe1\u606f\uff0cmessages\u8868\u5b58\u50a8\u5177\u4f53\u6d88\u606f\uff0c\u901a\u8fc7FOREIGN KEY\u5173\u8054\u5e76\u8bbe\u7f6eON DELETE CASCADE\u5b9e\u73b0\u7ea7\u8054\u5220\u9664\u3002\u8bb0\u5fc6\u7b56\u7565\u91c7\u7528\u4e24\u6bb5\u5f0f\u8bbe\u8ba1\uff1a\u65e9\u671f\u6d88\u606f\u7531LLM\u538b\u7f29\u4e3a\u6458\u8981\uff08\u4e0d\u8d85\u8fc7200\u5b57\uff09\uff0c\u4f5c\u4e3asystem message\u6ce8\u5165prompt\u524d\u7f6e\uff1b\u8fd1\u671f\u6d88\u606f\u5b8c\u6574\u4fdd\u7559\uff0c\u901a\u8fc7Token\u611f\u77e5\u88c1\u526a\u63a7\u5236\u4e0a\u4e0b\u6587\u957f\u5ea6\u3002_trim_by_tokens()\u65b9\u6cd5\u4ece\u6700\u65b0\u5f80\u6700\u65e9\u904d\u5386\uff0c\u9010\u6761\u7d2f\u52a0\u6d88\u606f\u7684token\u6570\uff08\u4f18\u5148tiktoken\u7cbe\u786e\u8ba1\u6570\uff0c\u4e0d\u53ef\u7528\u65f6\u964d\u7ea7\u4e3a\u5b57\u7b26\u6570/2\u4f30\u7b97\uff09\uff0c\u5f53\u7d2f\u8ba1token\u8d85\u8fc7\u9884\u7b97\u65f6\u505c\u6b62\u4fdd\u7559\u3002"),
  ];
}

function chapter4() {
  return [
    h1("\u7b2c4\u7ae0  \u524d\u7aef\u754c\u9762\u8bbe\u8ba1", true),
    h2("4.1 \u9875\u9762\u5e03\u5c40"),
    body("\u524d\u7aef\u91c7\u7528Streamlit\u7684wide\u5e03\u5c40\u6a21\u5f0f\uff0c\u5206\u4e3a\u4fa7\u8fb9\u680f\u548c\u4e3b\u533a\u57df\u4e24\u90e8\u5206\u3002\u4fa7\u8fb9\u680f\u5305\u542bAPI\u914d\u7f6e\u3001\u5bf9\u8bdd\u5217\u8868\u7ba1\u7406\u3001\u6587\u4ef6\u4e0a\u4f20\u4e09\u4e2a\u529f\u80fd\u9762\u677f\u3002\u4e3b\u533a\u57df\u5305\u542b\u6807\u9898\u680f\u3001\u5f53\u524d\u5bf9\u8bdd\u72b6\u6001\u3001\u5386\u53f2\u6d88\u606f\u6e32\u67d3\u548c\u804a\u5929\u8f93\u5165\u6846\u3002\u5f53\u524d\u6d3b\u8dc3\u5bf9\u8bdd\u4ee5\u84dd\u8272\u9ad8\u4eae\u6807\u8bb0\uff0c\u5bf9\u8bdd\u5217\u8868\u663e\u793a\u6807\u9898\u548c\u6d88\u606f\u6570\u91cf\u3002"),
    h2("4.2 \u4fa7\u8fb9\u680f\u5bf9\u8bdd\u7ba1\u7406"),
    body("\u4fa7\u8fb9\u680f\u5bf9\u8bdd\u7ba1\u7406\u652f\u6301\u5b8c\u6574\u7684CRUD\u64cd\u4f5c\uff1a\u65b0\u5efa\u5bf9\u8bdd\u901a\u8fc7POST /conversation/create\u521b\u5efa\uff0c\u5207\u6362\u5bf9\u8bdd\u901a\u8fc7GET /conversation/{id}\u52a0\u8f7d\u6d88\u606f\u5386\u53f2\uff0c\u5220\u9664\u5bf9\u8bdd\u901a\u8fc7DELETE /conversation/{id}\u7ea7\u8054\u5220\u9664\u3002\u6bcf\u6b21\u64cd\u4f5c\u540e\u81ea\u52a8\u5237\u65b0\u5bf9\u8bdd\u5217\u8868\uff0c\u4fdd\u8bc1UI\u72b6\u6001\u4e0e\u540e\u7aef\u4e00\u81f4\u3002"),
    h2("4.3 \u6587\u4ef6\u4e0a\u4f20\u4e0e\u667a\u80fd\u8def\u7531"),
    body("\u652f\u6301\u4e09\u79cd\u6587\u4ef6\u7c7b\u578b\u4e0a\u4f20\uff1aCSV\uff08\u6570\u636e\u5206\u6790\uff09\u3001PDF\uff08RAG\u95ee\u7b54\uff09\u3001\u56fe\u7247\uff08Vision\u63d0\u53d6\uff09\u3002\u4e0a\u4f20\u72b6\u6001\u5b9e\u65f6\u663e\u793a\u5728\u4fa7\u8fb9\u680f\u3002\u524d\u7aef\u81ea\u884c\u5224\u65ad\u6587\u4ef6\u7c7b\u578b\u548c\u610f\u56fe\u5339\u914d\u60c5\u51b5\uff0c\u667a\u80fd\u8def\u7531\u5230\u5bf9\u5e94\u7aef\u70b9\u3002"),
    ...buildTable(
      ["\u6761\u4ef6", "\u8c03\u7528\u7aef\u70b9"],
      [
        ["CSV\u5df2\u4e0a\u4f20+intent=data_agent", "POST /agent/analyze"],
        ["PDF\u5df2\u4e0a\u4f20+intent=rag_qa", "POST /rag/ask_with_pdf"],
        ["\u56fe\u7247\u5df2\u4e0a\u4f20+intent=vision_extract", "POST /vision/extract"],
        ["\u5176\u4ed6\u60c5\u51b5", "POST /chat\uff08\u7edf\u4e00\u5165\u53e3\uff09"],
      ],
      "\u88684-1 \u524d\u7aef\u667a\u80fd\u8def\u7531\u7b56\u7565"
    ),
    h2("4.4 \u591a\u7aef\u70b9\u534f\u540c"),
    body("handle_user_input()\u65b9\u6cd5\u5b9e\u73b0\u5b8c\u6574\u7684\u591a\u7aef\u70b9\u534f\u540c\u6d41\u7a0b\uff1a\u5148\u8c03\u7528\u610f\u56fe\u8bc6\u522bAPI\u5224\u65ad\u7528\u6237\u610f\u56fe\uff0c\u7136\u540e\u6839\u636e\u610f\u56fe\u7c7b\u578b\u548c\u5df2\u4e0a\u4f20\u6587\u4ef6\u7c7b\u578b\u51b3\u5b9a\u8c03\u7528\u7684\u540e\u7aef\u7aef\u70b9\u3002\u6bcf\u4e2a\u7aef\u70b9\u8c03\u7528\u90fd\u4f20\u9012conversation_id\uff0c\u786e\u4fdd\u5bf9\u8bdd\u4e0a\u4e0b\u6587\u7684\u4e00\u81f4\u6027\u3002\u8c03\u7528\u5b8c\u6210\u540e\u81ea\u52a8\u5237\u65b0\u5bf9\u8bdd\u5217\u8868\u3002"),
  ];
}

function chapter5() {
  return [
    h1("\u7b2c5\u7ae0  \u540e\u7eed\u89c4\u5212\u4e0e\u6f14\u8fdb\u65b9\u5411", true),
    h2("5.1 \u610f\u56fe\u8bc6\u522b\u7ea7\u8054\u4f18\u5316"),
    body("\u89c4\u5212\u4e2d\u7684\u610f\u56fe\u8bc6\u522b\u7ea7\u8054\u4f18\u5316\u65b9\u6848\u91c7\u7528\u4e09\u5c42\u7ea7\u8054\u67b6\u6784\u3002Layer 0\u4e3a\u786e\u5b9a\u6027\u5feb\u901a\u9053\uff0c\u5305\u542b\u95f2\u804a\u5feb\u901a\u9053\u3001\u5173\u952e\u8bcd\u89c4\u5219\u5f15\u64ce\u3001\u610f\u56fe\u5ef6\u7eed\u68c0\u6d4b\u3001Embedding\u76f8\u4f3c\u5ea6\u5339\u914d\u56db\u79cd\u77ed\u8def\u673a\u5236\uff0c\u5b9e\u73b0\u96f6LLM\u8c03\u7528\u62e6\u622a\u9ad8\u9891\u610f\u56fe\u3002Layer 1\u7528qwen-turbo\u5e26last_intent\u4e0a\u4e0b\u6587\u89e3\u51b3\u591a\u8f6e\u6307\u4ee3\u3002Layer 2\u4ec5\u5728\u4f4e\u7f6e\u4fe1\u65f6\u6ce8\u5165\u5b8c\u6574\u5386\u53f2\u5e76\u89e6\u53d1\u6f84\u6e05\u800c\u975e\u786c\u8def\u7531\u3002\u9884\u671f\u53ef\u51cf\u5c1150%\u4ee5\u4e0aLLM\u610f\u56fe\u8bc6\u522b\u8c03\u7528\u3002"),
    h2("5.2 Agent\u6c99\u7bb1\u5316\u6539\u9020"),
    body("\u5c06\u5f53\u524d\u7684exec\u76f4\u63a5\u6267\u884c\u6539\u4e3aDocker\u6c99\u7bb1\u6216RestrictedPython\u53d7\u63a7\u6267\u884c\u73af\u5883\uff0c\u6d88\u9664\u4efb\u610f\u4ee3\u7801\u6267\u884c\u7684\u5b89\u5168\u98ce\u9669\uff0c\u4f7fAgent\u80fd\u529b\u6ee1\u8db3\u751f\u4ea7\u73af\u5883\u5b89\u5168\u8981\u6c42\u3002Docker\u6c99\u7bb1\u65b9\u6848\u5b89\u5168\u6027\u6700\u9ad8\uff0cRestrictedPython\u65b9\u6848\u90e8\u7f72\u8f7b\u91cf\uff0c\u53ef\u6839\u636e\u5b9e\u9645\u573a\u666f\u9009\u62e9\u3002"),
    h2("5.3 \u6d41\u5f0f\u8f93\u51faSSE"),
    body("\u4e3a/chat\u7aef\u70b9\u589e\u52a0Server-Sent Events\u652f\u6301\uff0c\u5b9e\u73b0AI\u56de\u7b54\u7684\u9010\u5b57\u6d41\u5f0f\u8f93\u51fa\u3002\u524d\u7aef\u4f7f\u7528\u589e\u91cf\u6e32\u67d3\u66ff\u4ee3\u7b49\u5f85\u5b8c\u6574\u54cd\u5e94\uff0c\u663e\u8457\u63d0\u5347\u7528\u6237\u4f53\u9a8c\u3002"),
    h2("5.4 \u8bed\u4e49\u8bb0\u5fc6\u68c0\u7d22"),
    body("\u5728\u5f53\u524d\u7684conversation_id\u7cbe\u786e\u67e5\u8be2\u57fa\u7840\u4e0a\uff0c\u589e\u52a0\u8de8\u4f1a\u8bdd\u7684\u5411\u91cf\u5316\u8bed\u4e49\u68c0\u7d22\u80fd\u529b\u3002\u5c06\u9ad8\u91cd\u8981\u6027\u6d88\u606f\u5b58\u5165ChromaDB\u5411\u91cf\u5e93\uff0c\u901a\u8fc7\u8bed\u4e49\u76f8\u4f3c\u5ea6\u5339\u914d\u53ec\u56de\u5386\u53f2\u76f8\u5173\u77e5\u8bc6\u3002\u5f15\u5165LLM\u81ea\u52a8\u91cd\u8981\u6027\u8bc4\u5206\uff0c\u5b9e\u73b0\u5206\u5c42\u8bb0\u5fc6\uff1aWorking Memory\u5230Episodic Memory\u5230Semantic Memory\u3002"),
    h2("5.5 Docker\u5bb9\u5668\u5316\u90e8\u7f72"),
    body("\u7f16\u5199Dockerfile\u548cdocker-compose.yml\uff0c\u5b9e\u73b0\u524d\u540e\u7aef\u4e00\u952e\u5bb9\u5668\u5316\u90e8\u7f72\u3002\u7edf\u4e00\u73af\u5883\u53d8\u91cf\u7ba1\u7406\uff0c\u7b80\u5316\u4ece\u5f00\u53d1\u5230\u751f\u4ea7\u7684\u90e8\u7f72\u6d41\u7a0b\u3002Docker Compose\u53ef\u4e00\u952e\u542f\u52a8FastAPI\u540e\u7aef\u3001Streamlit\u524d\u7aef\u3001SQLite\u6301\u4e45\u5316\u5377\u548cChroma\u5411\u91cf\u5e93\u5377\uff0c\u5b9e\u73b0\u5f00\u7bb1\u5373\u7528\u3002"),
  ];
}

// ═══════════════════════════════════════════════════════
// 6. Document Assembly
// ═══════════════════════════════════════════════════════
const coverConfig = {
  palette: P,
  title: "\u7075\u7280\u667a\u52a9 \u9879\u76ee\u8bbe\u8ba1\u62a5\u544a",
  subtitle: "Lingxi Intelligent Assistant  v2.0",
  englishLabel: "PROJECT DESIGN REPORT",
  metaLines: [
    "\u7248\u672c\uff1av2.0 \u591a\u8f6e\u5bf9\u8bdd\u8bb0\u5fc6\u589e\u5f3a",
    "\u65e5\u671f\uff1a2026\u5e746\u6708",
    "\u6846\u67b6\uff1aFastAPI + Streamlit + LangChain",
    "\u6a21\u578b\uff1a\u901a\u4e49\u5343\u95ee (DashScope)",
  ],
  footerLeft: "LINGXI INTELLIGENT ASSISTANT",
  footerRight: "2026",
};

const doc = new Document({
  styles: {
    default: {
      document: {
        run: { font: { ascii: "Times New Roman", eastAsia: "SimSun" }, size: 24, color: "000000" },
        paragraph: { spacing: { line: 312 } },
      },
    },
  },
  sections: [
    // Section 1: Cover (no page numbers)
    {
      properties: {
        page: {
          size: { width: 11906, height: 16838 },
          margin: { top: 0, bottom: 0, left: 0, right: 0 },
        },
      },
      children: buildCoverR1(coverConfig),
    },
    // Section 2: TOC (Roman numerals)
    {
      properties: {
        page: {
          size: { width: 11906, height: 16838 },
          margin: { top: 1440, bottom: 1440, left: 1701, right: 1417 },
          pageNumbers: { start: 1, formatType: NumberFormat.UPPER_ROMAN },
        },
      },
      headers: {
        default: new Header({
          children: [new Paragraph({
            alignment: AlignmentType.RIGHT,
            children: [new TextRun({ text: "\u7075\u7280\u667a\u52a9 \u00b7 \u9879\u76ee\u8bbe\u8ba1\u62a5\u544a", size: 18, color: "808080", font: { eastAsia: "SimSun" } })],
          })],
        }),
      },
      footers: {
        default: new Footer({
          children: [new Paragraph({
            alignment: AlignmentType.CENTER,
            children: [new TextRun({ children: [PageNumber.CURRENT], size: 18, color: "808080" })],
          })],
        }),
      },
      children: [
        new Paragraph({
          alignment: AlignmentType.CENTER,
          spacing: { before: 480, after: 360 },
          children: [new TextRun({ text: "\u76ee  \u5f55", bold: true, size: 32, font: { eastAsia: "SimHei", ascii: "Times New Roman" } })],
        }),
        new TableOfContents("\u76ee\u5f55", { hyperlink: true, headingStyleRange: "1-3" }),
        new Paragraph({
          spacing: { before: 200 },
          children: [new TextRun({
            text: "\u6ce8\uff1a\u672c\u76ee\u5f55\u7531\u57df\u4ee3\u7801\u751f\u6210\uff0c\u8bf7\u5728Word\u4e2d\u53f3\u952e\u70b9\u51fb\u76ee\u5f55\u5e76\u9009\u62e9\u201c\u66f4\u65b0\u57df\u201d\u4ee5\u5237\u65b0\u9875\u7801\u3002",
            italics: true, size: 18, color: "888888"
          })]
        }),
        new Paragraph({ children: [new PageBreak()] }),
      ],
    },
    // Section 3: Body (Arabic page numbers, reset to 1)
    {
      properties: {
        page: {
          size: { width: 11906, height: 16838 },
          margin: { top: 1440, bottom: 1440, left: 1701, right: 1417 },
          pageNumbers: { start: 1, formatType: NumberFormat.DECIMAL },
        },
      },
      headers: {
        default: new Header({
          children: [new Paragraph({
            alignment: AlignmentType.RIGHT,
            children: [new TextRun({ text: "\u7075\u7280\u667a\u52a9 \u00b7 \u9879\u76ee\u8bbe\u8ba1\u62a5\u544a", size: 18, color: "808080", font: { eastAsia: "SimSun" } })],
          })],
        }),
      },
      footers: {
        default: new Footer({
          children: [new Paragraph({
            alignment: AlignmentType.CENTER,
            children: [new TextRun({ children: [PageNumber.CURRENT], size: 18, color: "808080" })],
          })],
        }),
      },
      children: [
        ...chapter1(),
        ...chapter2(),
        ...chapter3(),
        ...chapter4(),
        ...chapter5(),
      ],
    },
  ],
});

// ═══════════════════════════════════════════════════════
// 7. Generate
// ═══════════════════════════════════════════════════════
Packer.toBuffer(doc).then(buf => {
  const outPath = path.join(__dirname, "..", "reports", "\u7075\u7280\u667a\u52a9_\u8bbe\u8ba1\u62a5\u544a.docx");
  fs.writeFileSync(outPath, buf);
  console.log("DOCX generated: " + outPath);
  console.log("Size: " + (buf.length / 1024).toFixed(1) + " KB");
});
