import logging
import shutil
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.chains.rag_chain import RAGPipeline, build_llm
from app.config import get_settings, parse_cors_origins
from app.ingestion.pipeline import ingest_pdf
from app.vectorstore.manager import VectorStoreManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()
vector_manager: Optional[VectorStoreManager] = None
rag_pipeline: Optional[RAGPipeline] = None


def is_llm_configured() -> bool:
    provider = settings.llm_provider.lower()
    if provider == "gemini":
        return bool(settings.google_api_key.strip())
    return bool(settings.groq_api_key.strip())


def get_rag_pipeline() -> RAGPipeline:
    global rag_pipeline
    if not is_llm_configured():
        provider = settings.llm_provider
        key_name = "GOOGLE_API_KEY" if provider == "gemini" else "GROQ_API_KEY"
        raise HTTPException(
            status_code=503,
            detail=f"LLM not configured. Set {key_name} in backend/.env",
        )
    if rag_pipeline is None:
        rag_pipeline = RAGPipeline(settings, vector_manager)
    return rag_pipeline


@asynccontextmanager
async def lifespan(_: FastAPI):
    global vector_manager, rag_pipeline
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    (settings.data_dir / "uploads").mkdir(exist_ok=True)
    vector_manager = VectorStoreManager(settings)

    if is_llm_configured():
        try:
            build_llm(settings)
            rag_pipeline = RAGPipeline(settings, vector_manager)
            logger.info("LLM ready (provider=%s)", settings.llm_provider)
        except Exception as exc:
            logger.error("LLM init failed: %s", exc)
            rag_pipeline = None
    else:
        logger.warning("No API key found — queries will fail until backend/.env is configured")
        rag_pipeline = None

    yield


app = FastAPI(
    title="Document Q&A System",
    description="RAG-powered document intelligence API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=parse_cors_origins(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class QueryRequest(BaseModel):
    question: str


class QueryResponse(BaseModel):
    answer: str
    sources: list[dict]
    queries_used: list[str]


class UploadResponse(BaseModel):
    filename: str
    chunks_indexed: int
    total_chunks: int


class HealthResponse(BaseModel):
    status: str
    document_count: int
    llm_provider: str
    llm_configured: bool


@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse(
        status="ok",
        document_count=vector_manager.document_count if vector_manager else 0,
        llm_provider=settings.llm_provider,
        llm_configured=is_llm_configured(),
    )


@app.post("/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    upload_dir = settings.data_dir / "uploads"
    safe_name = f"{uuid.uuid4().hex}_{Path(file.filename).name}"
    dest = upload_dir / safe_name

    try:
        with dest.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        chunks = ingest_pdf(dest, settings)
        count = vector_manager.add_documents(chunks)

        return UploadResponse(
            filename=file.filename,
            chunks_indexed=count,
            total_chunks=vector_manager.document_count,
        )
    except ValueError as exc:
        dest.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        dest.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {exc}") from exc


@app.post("/query", response_model=QueryResponse)
def query_documents(body: QueryRequest):
    if not body.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    try:
        pipeline = get_rag_pipeline()
        result = pipeline.query(body.question.strip())
        return QueryResponse(**result)
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Query failed: {exc}") from exc
