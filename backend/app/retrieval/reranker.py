from langchain_core.documents import Document
from sentence_transformers import CrossEncoder

from app.config import Settings


class CrossEncoderReranker:
    def __init__(self, settings: Settings):
        self.top_k = settings.top_k_rerank
        self.model = CrossEncoder(settings.reranker_model)

    def rerank(self, query: str, documents: list[Document]) -> list[Document]:
        if not documents:
            return []

        pairs = [[query, doc.page_content] for doc in documents]
        scores = self.model.predict(pairs)

        ranked = sorted(zip(documents, scores), key=lambda x: x[1], reverse=True)
        return [doc for doc, _ in ranked[: self.top_k]]
