import os
import tempfile
import json
from typing import Optional

import pandas as pd
import streamlit as st
import requests

# 后端 API 基础地址
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

def main():
    """Streamlit 主入口。"""
    
    st.set_page_config(
        page_title="Enterprise AI Copilot",
        page_icon="🤖",
        layout="wide",
    )
    
    st.title("🤖 Enterprise AI Copilot")
    st.caption("整合前后端分离架构：通过 REST API 调用后端服务")
    
    # 侧边栏：配置
    with st.sidebar:
        st.header("⚙️ 配置")
        api_base = st.text_input(
            "Backend API URL",
            value=API_BASE_URL,
        )
        st.caption("后端 API 的访问地址，默认 http://localhost:8000")
        st.divider()
        st.markdown("**健康检查状态：**")
        if st.button("检查后端连接"):
            try:
                resp = requests.get(f"{api_base}/health", timeout=3)
                if resp.status_code == 200:
                    st.success("✅ 连接成功")
                    st.json(resp.json())
                else:
                    st.error(f"❌ 状态码异常: {resp.status_code}")
            except Exception as e:
                st.error(f"❌ 连接失败: {str(e)}")
    
    # 文件上传区
    st.subheader("📁 上传文件")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        uploaded_csv = st.file_uploader("📊 CSV（数据分析）", type=["csv"])
    with col2:
        uploaded_pdf = st.file_uploader("📄 PDF（RAG 问答）", type=["pdf"])
    with col3:
        uploaded_img = st.file_uploader("🖼️ 图片（Vision）", type=["png", "jpg", "jpeg", "webp"])
    
    # 问题输入区
    st.subheader("💬 提问")
    question = st.text_area(
        "输入你的问题",
        height=100,
        placeholder="例如：\n- 统计 furnishingstatus 各类别的数量并画条形图\n- 这张发票截图里金额是多少？\n- 员工手册里病假最多几天？"
    )
    
    go = st.button("🚀 开始", type="primary", use_container_width=True)
    
    if go:
        if not question.strip():
            st.warning("⚠️ 请输入问题")
            st.stop()
            
        # 1. 意图识别 (API)
        st.divider()
        st.subheader("🎯 意图识别")
        with st.spinner("正在请求后端识别意图..."):
            try:
                intent_resp = requests.post(
                    f"{api_base}/intent/recognize",
                    json={"question": question},
                    timeout=10
                )
                intent_resp.raise_for_status()
                ir = intent_resp.json()
            except Exception as e:
                st.error(f"调用意图识别 API 失败: {e}")
                st.stop()

        col_ir1, col_ir2, col_ir3 = st.columns(3)
        with col_ir1:
            st.metric("意图", ", ".join(ir.get("intent", [])) or "unknown")
        with col_ir2:
            st.metric("置信度", f"{ir.get('confidence', 0):.2%}")
        with col_ir3:
            st.metric("槽位", str(ir.get("slots", {})))
            
        st.info(ir.get("route_description", ""))
        
        # 2. 路由到具体能力
        st.divider()
        st.subheader("📤 执行结果")
        
        intents = ir.get("intent", [])
        
        for it in intents:
            if it == "rag_qa":
                if not uploaded_pdf:
                    st.warning("⚠️ RAG 问答需要上传 PDF 文件")
                    continue
                with st.spinner("正在通过 API 请求 RAG 问答..."):
                    try:
                        files = {"file": (uploaded_pdf.name, uploaded_pdf.getvalue(), "application/pdf")}
                        data = {"question": question}
                        rag_resp = requests.post(f"{api_base}/rag/ask_with_pdf", files=files, data=data, timeout=30)
                        rag_resp.raise_for_status()
                        result = rag_resp.json()
                        
                        st.success("**RAG 回答：**")
                        st.markdown(result["answer"])
                        
                        with st.expander("📚 引用来源", expanded=False):
                            for i, cite in enumerate(result.get("citations", []), 1):
                                st.markdown(f"**[{i}]** 来源: {cite.get('source')}, 页码: {cite.get('page')}")
                                st.caption(cite.get("content"))
                                
                        with st.expander("🔍 Trace", expanded=False):
                            st.json(result.get("trace", {}))
                    except Exception as e:
                        st.error(f"RAG API 失败: {e}")

            elif it == "data_agent":
                if not uploaded_csv:
                    st.warning("⚠️ 数据分析需要上传 CSV 文件")
                    continue
                
                # 预览
                import io
                df = pd.read_csv(io.BytesIO(uploaded_csv.getvalue()))
                st.markdown("**数据预览：**")
                st.dataframe(df.head(), use_container_width=True)
                
                with st.spinner("正在通过 API 请求数据分析..."):
                    try:
                        files = {"file": (uploaded_csv.name, uploaded_csv.getvalue(), "text/csv")}
                        data = {"question": question}
                        agent_resp = requests.post(f"{api_base}/agent/analyze", files=files, data=data, timeout=60)
                        agent_resp.raise_for_status()
                        result = agent_resp.json()
                        
                        with st.expander("📝 生成的代码", expanded=True):
                            st.code(result.get("code", ""), language="python")
                            
                        st.success("**执行结果：**")
                        st.text(result.get("answer", ""))
                        
                        chart_path = result.get("chart")
                        if chart_path:
                            st.info(f"后端已生成图表并保存于: {chart_path} (当前架构需提供图片下载接口才可展示)")
                            
                        with st.expander("🔍 Trace", expanded=False):
                            st.json(result.get("trace", {}))
                    except Exception as e:
                        st.error(f"Agent API 失败: {e}")

            elif it == "vision_extract":
                if not uploaded_img:
                    st.warning("⚠️ Vision 提取需要上传图片")
                    continue
                
                st.image(uploaded_img, width=400)
                
                with st.spinner("正在通过 API 请求图片识别..."):
                    try:
                        files = {"file": (uploaded_img.name, uploaded_img.getvalue(), uploaded_img.type)}
                        data = {"question": question}
                        vision_resp = requests.post(f"{api_base}/vision/extract", files=files, data=data, timeout=30)
                        vision_resp.raise_for_status()
                        result = vision_resp.json()
                        
                        st.success("**识别结果：**")
                        st.markdown(result.get("answer", ""))
                        
                        with st.expander("📋 结构化数据（JSON）", expanded=True):
                            st.json(result.get("contract", {}))
                            
                        with st.expander("🔍 Trace", expanded=False):
                            st.json(result.get("trace", {}))
                    except Exception as e:
                        st.error(f"Vision API 失败: {e}")

            else:
                st.info("该意图 (general) 未在后端 API 暴露处理逻辑。可后续在后端添加相应的 REST 端点。")

if __name__ == "__main__":
    main()
