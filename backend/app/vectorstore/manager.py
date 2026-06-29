from pathlib import Path

from typing import Optional

from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

from app.config import Settings


class VectorStoreManager:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.embeddings = HuggingFaceEmbeddings(
            model_name=settings.embedding_model,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
        self._store: Optional[FAISS] = None
        self.settings.vector_store_dir.mkdir(parents=True, exist_ok=True)
        self._load_if_exists()

    def _index_path(self) -> Path:
        return self.settings.vector_store_dir / "index.faiss"

    def _load_if_exists(self) -> None:
        if self._index_path().exists():
            self._store = FAISS.load_local(
                str(self.settings.vector_store_dir),
                self.embeddings,
                allow_dangerous_deserialization=True,
            )

    @property
    def store(self) -> FAISS:
        if self._store is None:
            raise RuntimeError("No documents indexed yet")
        return self._store

    def add_documents(self, documents: list[Document]) -> int:
        if not documents:
            return 0
        if self._store is None:
            self._store = FAISS.from_documents(documents, self.embeddings)
        else:
            self._store.add_documents(documents)
        self.persist()
        return len(documents)

    def persist(self) -> None:
        if self._store is not None:
            self._store.save_local(str(self.settings.vector_store_dir))

    def as_retriever(self, k: int):
        return self.store.as_retriever(search_kwargs={"k": k})

    @property
    def document_count(self) -> int:
        return self._store.index.ntotal if self._store else 0
