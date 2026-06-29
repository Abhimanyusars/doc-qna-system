# AI-Powered Document Q&A System (RAG)

A document intelligence system that lets you upload PDFs and ask questions grounded in their content. Built with LangChain, local HuggingFace embeddings, FAISS vector search, cross-encoder re-ranking, and multi-query retrieval.

## Architecture

```
PDF Upload → PyMuPDF/pdfplumber → Chunking → Embeddings (MiniLM)
    → FAISS Index → Multi-Query Retrieval → Cross-Encoder Re-rank
    → LLM (Groq / Gemini) → Answer + Sources
```

| Layer | Tool | Why |
|-------|------|-----|
| Framework | LangChain (Python) | Connects loaders, splitters, chains |
| PDF parsing | PyMuPDF / pdfplumber | Free, local, no API needed |
| Embeddings | HuggingFace `all-MiniLM-L6-v2` | Free, runs locally |
| Vector store | FAISS | Free, local, no database needed |
| LLM | Groq API or Google Gemini | Fast inference, generous free tiers |
| Re-ranking | `cross-encoder/ms-marco-MiniLM-L-6-v2` | Improves retrieval precision |
| UI | React + Vite | Modern web interface |

## Quick Start

### 1. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Add your GROQ_API_KEY or GOOGLE_API_KEY
uvicorn app.main:app --reload --port 8000
```

On first run, HuggingFace models (~100 MB) are downloaded automatically.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173).

### 3. Use it

1. Upload a PDF via the sidebar.
2. Ask a question in the chat.
3. View the answer with expandable source citations and the search queries used.

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Backend status and chunk count |
| `POST` | `/upload` | Upload and index a PDF (`multipart/form-data`) |
| `POST` | `/query` | Ask a question (`{"question": "..."}`) |

Interactive docs: [http://localhost:8000/docs](http://localhost:8000/docs)

## Configuration

All settings are in `backend/.env`:

- `LLM_PROVIDER` — `groq` (default) or `gemini`
- `GROQ_API_KEY` / `GOOGLE_API_KEY` — API keys for the chosen provider
- `CHUNK_SIZE`, `CHUNK_OVERLAP` — document splitting parameters
- `TOP_K_RETRIEVAL`, `TOP_K_RERANK` — retrieval and re-ranking depth
- `MULTI_QUERY_COUNT` — number of query variants generated per question

## Project Structure

```
Doc QnA System/
├── backend/
│   ├── app/
│   │   ├── ingestion/      # PDF parsing & chunking
│   │   ├── vectorstore/    # FAISS index management
│   │   ├── retrieval/      # Multi-query + re-ranking
│   │   ├── chains/         # RAG pipeline & LLM
│   │   ├── config.py
│   │   └── main.py         # FastAPI server
│   ├── requirements.txt
│   └── .env.example
├── frontend/               # React + Vite UI
└── README.md
```

## Resume Highlights

- Built a document intelligence system using **LangChain** and LLM APIs
- Implemented document ingestion pipeline (PDF parsing, chunking, embeddings)
- Designed semantic search using **FAISS**
- Improved answer accuracy using **re-ranking** and **multi-query retrieval**
