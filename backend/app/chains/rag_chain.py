from langchain_core.language_models import BaseChatModel
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from app.config import Settings
from app.retrieval.multi_query import generate_query_variants, multi_query_retrieve
from app.retrieval.reranker import CrossEncoderReranker
from app.vectorstore.manager import VectorStoreManager

QA_PROMPT = ChatPromptTemplate.from_template(
    """You are a helpful document Q&A assistant. Answer the question using ONLY the
provided context. If the answer is not in the context, say you don't have enough
information in the uploaded documents. Be concise and cite the source document
name when relevant.

Context:
{context}

Question: {question}

Answer:"""
)


def _format_docs(docs) -> str:
    parts = []
    for i, doc in enumerate(docs, 1):
        source = doc.metadata.get("source", "unknown")
        parts.append(f"[{i}] (Source: {source})\n{doc.page_content}")
    return "\n\n".join(parts)


def build_llm(settings: Settings) -> BaseChatModel:
    provider = settings.llm_provider.lower()
    if provider == "gemini":
        if not settings.google_api_key:
            raise ValueError("GOOGLE_API_KEY is required when LLM_PROVIDER=gemini")
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=settings.gemini_model,
            google_api_key=settings.google_api_key,
            temperature=0.2,
        )

    if not settings.groq_api_key:
        raise ValueError("GROQ_API_KEY is required when LLM_PROVIDER=groq")
    from langchain_groq import ChatGroq

    return ChatGroq(
        model=settings.groq_model,
        groq_api_key=settings.groq_api_key,
        temperature=0.2,
    )


class RAGPipeline:
    def __init__(self, settings: Settings, vector_manager: VectorStoreManager):
        self.settings = settings
        self.vector_manager = vector_manager
        self._llm = None
        self._reranker = None

    @property
    def llm(self) -> BaseChatModel:
        if self._llm is None:
            self._llm = build_llm(self.settings)
        return self._llm

    @property
    def reranker(self) -> CrossEncoderReranker:
        if self._reranker is None:
            self._reranker = CrossEncoderReranker(self.settings)
        return self._reranker

    def _get_retriever(self):
        return self.vector_manager.as_retriever(k=self.settings.top_k_retrieval)

    def query(self, question: str) -> dict:
        if self.vector_manager.document_count == 0:
            return {
                "answer": "No documents have been uploaded yet. Please upload a PDF first.",
                "sources": [],
                "queries_used": [question],
            }

        retriever = self._get_retriever()
        queries = generate_query_variants(
            question, self.llm, self.settings.multi_query_count
        )
        retrieved = multi_query_retrieve(
            queries, retriever, self.settings.top_k_retrieval
        )
        reranked = self.reranker.rerank(question, retrieved)

        context = _format_docs(reranked)
        chain = QA_PROMPT | self.llm | StrOutputParser()
        answer = chain.invoke({"context": context, "question": question})

        sources = [
            {
                "source": doc.metadata.get("source", "unknown"),
                "excerpt": doc.page_content[:300] + ("..." if len(doc.page_content) > 300 else ""),
            }
            for doc in reranked
        ]

        return {
            "answer": answer,
            "sources": sources,
            "queries_used": queries,
        }
