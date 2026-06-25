"""
agent_service.py — 数据分析 Agent 服务

职责：
1. 自然语言 → Pandas 代码生成
2. 代码执行与结果捕获
3. 支持图表生成

核心思想：
- LLM 负责理解自然语言，生成代码
- 代码负责真实执行，得到确定的结果
- 执行是确定性的，结果可验证
"""

import io
import os
import re
import sys
from typing import Any, Dict, Optional

import pandas as pd

from langchain_community.chat_models import ChatTongyi

from backend.config import get_config
from backend.trace import Trace


class AgentService:
    """数据分析 Agent 服务。
    
    使用方式：
        service = AgentService()
        df = pd.read_csv("data.csv")
        result = service.analyze(df, "统计各部门人数")
        print(result["answer"])
        print(result["code"])
    """
    
    def __init__(self):
        cfg = get_config()
        self.llm = ChatTongyi(
            model=cfg.llm_model,
            temperature=cfg.llm_temperature,
        )
    
    def _build_df_meta(self, df: pd.DataFrame) -> Dict[str, Any]:
        """构造 DataFrame 元信息（给 LLM 看）。
        
        为什么要给 LLM 看元信息？
        - LLM 不知道你的数据有哪些列
        - 给它看 sample 可以帮助理解数据格式
        - dtypes 帮助它知道哪些列是数值、哪些是字符串
        """
        return {
            "shape": df.shape,
            "columns": list(df.columns),
            "dtypes": df.dtypes.astype(str).to_dict(),
            "sample": df.sample(n=min(5, len(df)), random_state=42).to_string(index=False),
        }
    
    def _generate_code(self, df_meta: Dict[str, Any], question: str, conversation_context: str = "") -> str:
        """让 LLM 生成 Pandas 代码。"""
        conv_section = ""
        if conversation_context:
            conv_section = f"[对话上下文]\n以下是用户之前的对话，当前问题是此对话的延续：\n{conversation_context}\n\n"

        prompt = f"""{conv_section}你是数据分析专家。根据以下 DataFrame 元信息和用户问题，生成 Pandas 代码。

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
5. 代码要简洁，不要有多余的注释"""
        if conversation_context:
            prompt += "\n6. 如果问题涉及对话上下文中提到的分析步骤或结果，请参考上下文理解用户意图"

        resp = self.llm.invoke(prompt)
        code = resp.content.strip()

        # 去掉 ```python 包裹
        code = re.sub(r"^```(?:python)?\s*", "", code, flags=re.IGNORECASE)
        code = re.sub(r"\s*```$", "", code)

        return code
    
    def _execute_code(self, code: str, df: pd.DataFrame) -> str:
        """执行代码，捕获 stdout。
        
        安全警告：
        - exec 执行任意代码有安全风险
        - 生产环境建议用沙箱（如 Docker、RestrictedPython）
        """
        import numpy as np
        
        # 重定向 stdout
        old_stdout = sys.stdout
        sys.stdout = io.StringIO()
        
        try:
            # 准备执行环境
            exec_globals = {
                "df": df,
                "pd": pd,
                "np": np,
            }
            
            # 如果代码中用到 matplotlib，也加进去
            if "plt" in code or "matplotlib" in code:
                import matplotlib
                matplotlib.use("Agg")  # 非交互式后端
                import matplotlib.pyplot as plt
                exec_globals["plt"] = plt
                exec_globals["matplotlib"] = matplotlib
            
            exec(code, exec_globals)
            output = sys.stdout.getvalue()
            
        except Exception as e:
            output = f"执行出错: {e}"
        finally:
            sys.stdout = old_stdout
        
        return output
    
    def analyze(
        self,
        df: pd.DataFrame,
        question: str,
        conversation_context: str = "",
        trace: Optional[Trace] = None,
    ) -> Dict[str, Any]:
        """分析数据：自然语言 → Pandas 代码 → 执行结果。

        Args:
            df: 用户上传的 DataFrame
            question: 用户的自然语言问题
            conversation_context: 对话历史上下文
            trace: 可选的 Trace 实例

        Returns:
            dict: {"answer": 执行结果, "code": 生成的代码, "chart": 图表路径(如果有)}
        """
        # Step 1: 构造元信息
        df_meta = self._build_df_meta(df)

        if trace:
            trace.mark("build_meta", True, {"rows": df_meta["shape"][0], "cols": df_meta["shape"][1]})

        # Step 2: 生成代码（注入对话上下文）
        code = self._generate_code(df_meta, question, conversation_context)

        if trace:
            trace.mark("generate_code", True, {"code_lines": len(code.split("\n"))})

        # Step 3: 执行代码
        output = self._execute_code(code, df)

        if trace:
            trace.mark("execute_code", True, {"output_chars": len(output)})

        # 检查是否生成了图表
        chart_path = None
        if os.path.exists("chart.png"):
            chart_path = "chart.png"

        return {
            "answer": output,
            "code": code,
            "chart": chart_path,
        }
    
    def analyze_csv(
        self,
        csv_bytes: bytes,
        question: str,
        conversation_context: str = "",
        trace: Optional[Trace] = None,
    ) -> Dict[str, Any]:
        """分析 CSV 文件。

        Args:
            csv_bytes: CSV 文件的字节内容
            question: 用户的自然语言问题
            conversation_context: 对话历史上下文
            trace: 可选的 Trace 实例

        Returns:
            dict: {"answer": 执行结果, "code": 生成的代码, "chart": 图表路径(如果有)}
        """
        # 读取 CSV
        df = pd.read_csv(io.BytesIO(csv_bytes))

        if trace:
            trace.mark("load_csv", True, {"rows": len(df), "cols": len(df.columns)})

        return self.analyze(df, question, conversation_context, trace)
