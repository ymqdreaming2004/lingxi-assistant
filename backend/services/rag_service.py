"""
rag_service.py — RAG 检索增强生成服务

职责：
1. PDF 文档加载与切分
2. 向量化与存储（Chroma）
3. 相似度检索
4. 带引用溯源的答案生成

核心思想：
- 答案必须"有出处"
- 用户要的不是"像对的答案"，而是"能查到出处的答案"
"""

import os
import tempfile
from typing import Any, Dict, List, Optional

from langchain_community.chat_models import ChatTongyi
from langchain_community.document_loaders import PyMuPDFLoader
from langchain_community.embeddings import DashScopeEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter

from backend.config import get_config
from backend.trace import Trace


class RagService:
    """RAG 检索增强生成服务。
    
    使用方式：
        service = RagService()
        
        # 1. 导入文档
        service.ingest(pdf_bytes, collection="hr_docs")
        
        # 2. 检索并回答
        result = service.ask("病假最多几天？", collection="hr_docs")
        print(result["answer"])
        print(result["citations"])
    """
    
    def __init__(self):
        cfg = get_config()
        self.cfg = cfg
        
        # 初始化 Embeddings
        self.embeddings = DashScopeEmbeddings(
            model=cfg.embedding_model,
        )
        
        # 初始化 LLM
        self.llm = ChatTongyi(
            model=cfg.llm_model,
            temperature=cfg.llm_temperature,
        )
        
        # 文本切分器
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=cfg.chunk_size,
            chunk_overlap=cfg.chunk_overlap,
            separators=["\n\n", "\n", "。", "！", "？", "；", " "],
        )
    
    def ingest(
        self,
        pdf_bytes: bytes,
        collection: str = "default",
        trace: Optional[Trace] = None,
    ) -> Dict[str, Any]:
        """导入 PDF 文档到向量库。
        
        Args:
            pdf_bytes: PDF 文件的字节内容
            collection: 集合名称（用于隔离不同文档库）
            trace: 可选的 Trace 实例
            
        Returns:
            dict: {"chunks": 切分数量, "collection": 集合名称}
        """
        # 保存到临时文件
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            tmp.write(pdf_bytes)
            tmp_path = tmp.name
        
        try:
            # 加载 PDF
            docs = PyMuPDFLoader(tmp_path).load()
            
            # 切分
            chunks = self.splitter.split_documents(docs)
            
            if trace:
                trace.mark("split", True, {"chunks": len(chunks)})
            
            # 向量化并存储
            persist_dir = os.path.join(self.cfg.chroma_persist_dir, collection)
            store = Chroma.from_documents(
                chunks,
                self.embeddings,
                persist_directory=persist_dir,
            )
            
            if trace:
                trace.mark("embed_store", True, {"persist_dir": persist_dir})
            
            return {
                "chunks": len(chunks),
                "collection": collection,
            }
        finally:
            # 清理临时文件
            os.unlink(tmp_path)
    
    def retrieve(
        self,
        question: str,
        collection: str = "default",
        k: Optional[int] = None,
        trace: Optional[Trace] = None,
    ) -> Dict[str, Any]:
        """检索相关文档。
        
        Args:
            question: 用户问题
            collection: 集合名称
            k: 返回的文档数量
            trace: 可选的 Trace 实例
            
        Returns:
            dict: {"context": 拼接的上下文, "citations": 引用列表}
        """
        k = k or self.cfg.retrieval_k
        persist_dir = os.path.join(self.cfg.chroma_persist_dir, collection)
        
        # 加载向量库
        store = Chroma(
            persist_directory=persist_dir,
            embedding_function=self.embeddings,
        )
        
        # 检索
        retriever = store.as_retriever(search_kwargs={"k": k})
        results = retriever.invoke(question)
        
        if trace:
            trace.mark("retrieval", True, {"k": k, "docs_found": len(results)})
        
        # 构造上下文和引用
        context = "\n\n".join([doc.page_content for doc in results])
        citations = [
            {
                "source": doc.metadata.get("source", "unknown"),
                "page": doc.metadata.get("page", "?"),
                "content": doc.page_content[:200] + "...",
            }
            for doc in results
        ]
        
        return {
            "context": context,
            "citations": citations,
        }
    
    def generate(
        self,
        question: str,
        context: str,
        conversation_context: str = "",
        trace: Optional[Trace] = None,
    ) -> str:
        """根据上下文生成答案。

        Args:
            question: 用户问题
            context: 检索到的文档上下文
            conversation_context: 对话历史上下文（用于多轮追问）
            trace: 可选的 Trace 实例

        Returns:
            str: 生成的答案
        """
        # 构造 prompt（注入对话上下文）
        conv_section = ""
        if conversation_context:
            conv_section = f"[对话上下文]\n以下是用户之前与助手的对话，当前问题是此对话的延续：\n{conversation_context}\n\n"

        prompt = f"""{conv_section}根据以下文档内容回答问题。

文档内容：
{context}

问题：{question}

要求：
1. 只根据文档内容回答，不要编造
2. 如果文档中没有相关信息，请说"文档中未找到相关信息"
3. 在答案中标注来源（如"根据文档第X页..."）
4. 如果问题涉及对话上下文中提到的内容，请结合上下文理解问题"""
        if conversation_context:
            prompt += "\n5. 注意：用户的问题可能是对之前检索结果的追问，请结合对话上下文理解"

        resp = self.llm.invoke(prompt)
        answer = resp.content if isinstance(resp.content, str) else resp.content[0].get("text", "")

        if trace:
            trace.mark("generation", True, {"answer_chars": len(answer)})

        return answer
    
    def ask(
        self,
        question: str,
        collection: str = "default",
        k: Optional[int] = None,
        conversation_context: str = "",
        trace: Optional[Trace] = None,
    ) -> Dict[str, Any]:
        """完整的 RAG 问答流程：检索 + 生成。

        Args:
            question: 用户问题
            collection: 集合名称
            k: 返回的文档数量
            conversation_context: 对话历史上下文
            trace: 可选的 Trace 实例

        Returns:
            dict: {"answer": 答案, "citations": 引用列表}
        """
        # 检索
        retrieved = self.retrieve(question, collection, k, trace)

        # 生成（注入对话上下文）
        answer = self.generate(question, retrieved["context"], conversation_context, trace)

        return {
            "answer": answer,
            "citations": retrieved["citations"],
        }
    
    def ask_with_pdf(
        self,
        question: str,
        pdf_bytes: bytes,
        conversation_context: str = "",
        trace: Optional[Trace] = None,
    ) -> Dict[str, Any]:
        """一次性 RAG：上传 PDF + 提问（不持久化）。

        适用于：用户临时上传一个 PDF 问问题，不需要持久化。

        Args:
            question: 用户问题
            pdf_bytes: PDF 文件的字节内容
            conversation_context: 对话历史上下文
            trace: 可选的 Trace 实例

        Returns:
            dict: {"answer": 答案, "citations": 引用列表}
        """
        # 保存到临时文件
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            tmp.write(pdf_bytes)
            tmp_path = tmp.name

        try:
            # 加载 + 切分
            docs = PyMuPDFLoader(tmp_path).load()
            chunks = self.splitter.split_documents(docs)

            if trace:
                trace.mark("split", True, {"chunks": len(chunks)})

            # 向量化（内存中，不持久化）
            store = Chroma.from_documents(chunks, self.embeddings)

            if trace:
                trace.mark("embed", True, {})

            # 检索
            retriever = store.as_retriever(search_kwargs={"k": self.cfg.retrieval_k})
            results = retriever.invoke(question)

            if trace:
                trace.mark("retrieval", True, {"docs_found": len(results)})

            # 构造上下文和引用
            context = "\n\n".join([doc.page_content for doc in results])
            citations = [
                {
                    "source": doc.metadata.get("source", "unknown"),
                    "page": doc.metadata.get("page", "?"),
                    "content": doc.page_content[:200] + "...",
                }
                for doc in results
            ]

            # 生成答案（注入对话上下文）
            answer = self.generate(question, context, conversation_context, trace)

            return {
                "answer": answer,
                "citations": citations,
            }
        finally:
            os.unlink(tmp_path)
