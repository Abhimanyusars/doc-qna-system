from pathlib import Path

from langchain_core.documents import Document

from app.config import Settings
from app.ingestion.chunker import chunk_documents
from app.ingestion.pdf_parser import parse_pdf


def ingest_pdf(file_path: Path, settings: Settings) -> list[Document]:
    text = parse_pdf(file_path)
    base_doc = Document(
        page_content=text,
        metadata={"source": file_path.name, "file_path": str(file_path)},
    )
    return chunk_documents([base_doc], settings)
