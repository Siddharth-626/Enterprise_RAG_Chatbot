# Enterprise Knowledge Assistant — Backend

A production-grade **Retrieval-Augmented Generation (RAG)** API built with FastAPI.
Upload documents, ask questions, and receive cited answers powered by hybrid search and LLM generation.

---

## Architecture Overview

```
Client ──► FastAPI ──► Services ──► RAG Pipeline
                                      │
                    ┌─────────────────┼─────────────────┐
                    ▼                 ▼                 ▼
              Document Parser    Hybrid Search      Generator
              & Chunker          (Dense + BM25)     (OpenAI / Ollama)
                    │                 │
                    ▼                 ▼
              Embedder          Cross-Encoder
              (ST / OpenAI)     Reranker
                    │
                    ▼
                Pinecone Vector DB ◄── Redis Cache
```

### Key Design Decisions

| Decision | Rationale |
|---|---|
| **Hybrid search (dense + BM25)** | Dense embeddings capture semantic similarity; BM25 catches exact keyword matches. RRF merges both. |
| **Cross-encoder reranker** | Cheap bi-encoder retrieval first, then expensive cross-encoder only on top-20 candidates. |
| **Token-aware chunking** | Tiktoken-based splitting respects model context limits; sentence-aware boundaries preserve meaning. |
| **BM25 in-memory** | Rebuilt from Pinecone metadata on startup. Fast for corpora < 1M chunks; swap to Elasticsearch for larger scale. |
| **Redis response cache** | Deterministic hash of question + filters. Avoids redundant LLM calls. |
| **Provider abstraction** | Embedder and LLM wrap both OpenAI and local (SentenceTransformers / Ollama) behind a uniform interface. |

---

## Project Structure

```
backend/
├── app/
│   ├── api/
│   │   ├── routes/
│   │   │   ├── ask.py              # POST /ask
│   │   │   ├── documents.py        # POST /upload-documents, GET /documents, DELETE /documents/{id}
│   │   │   └── feedback.py         # POST /feedback
│   │   └── router.py               # Aggregated router
│   ├── core/
│   │   ├── config.py               # Pydantic Settings (env-driven)
│   │   └── logging.py              # Structured logging (structlog)
│   ├── models/
│   │   └── schemas.py              # Pydantic request/response models
│   ├── rag/
│   │   ├── bm25_store.py           # In-memory BM25 index
│   │   ├── chunker.py              # Token-aware text splitter
│   │   ├── embedder.py             # Embedding providers
│   │   ├── generator.py            # LLM answer generation
│   │   ├── hybrid_search.py        # Dense + BM25 with RRF
│   │   ├── parser.py               # PDF / DOCX / TXT / MD parsers
│   │   ├── pipeline.py             # High-level ingest & answer
│   │   ├── reranker.py             # Cross-encoder reranking
│   │   └── vector_store.py         # Pinecone CRUD
│   ├── services/
│   │   ├── document_service.py     # Document orchestration
│   │   └── feedback_service.py     # Feedback logging
│   ├── utils/
│   │   └── cache.py                # Redis caching layer
│   └── main.py                     # FastAPI app factory
├── tests/
│   ├── conftest.py
│   ├── test_api.py
│   ├── test_chunker.py
│   └── test_parser.py
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

---

## Quick Start

### Prerequisites

- Docker & Docker Compose **or** Python 3.11+
- An OpenAI API key (or Ollama running locally)

### 1. Configure environment

```bash
cp .env.example .env
# Edit .env — set OPENAI_API_KEY at minimum
```

### 2a. Run with Docker (recommended)

```bash
docker compose up --build
```

This starts two services:

| Service | Port |
|---|---|
| Backend API | `http://localhost:8000` |
| Redis | `localhost:6379` |

### 2b. Run locally (development)

```bash
# Set Pinecone credentials in .env
# (PINECONE_API_KEY, PINECONE_INDEX_NAME, PINECONE_NAMESPACE)

# Start Redis separately (e.g. via Docker)
docker run -d -p 6379:6379 redis:7-alpine

# Install Python deps
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt

# Start the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 3. Open the docs

```
http://localhost:8000/docs
```

---

## API Reference

### `POST /upload-documents`

Upload one or more files with optional metadata.

```bash
curl -X POST http://localhost:8000/upload-documents \
  -F "files=@HR_Policy.pdf" \
  -F "files=@Finance_Report.docx" \
  -F 'metadata={"department":"finance","year":"2024"}'
```

### `POST /ask`

Ask a question against the knowledge base.

```json
{
  "question": "What is the company's leave policy?",
  "filters": {"department": "hr"},
  "top_k": 5
}
```

Response includes the answer text and citations:

```json
{
  "answer": "Employees are entitled to 20 days of annual leave [Doc: HR_Policy.pdf | Page: 12].",
  "citations": [
    {"document": "HR_Policy.pdf", "page": 12, "chunk_text": "..."}
  ],
  "cached": false
}
```

### `POST /feedback`

```json
{
  "question": "What is the leave policy?",
  "answer": "Employees are entitled to...",
  "rating": 5
}
```

### `GET /documents`

List all ingested documents.

### `DELETE /documents/{document_id}`

Remove a document and all its chunks.

---

## Running Tests

```bash
pip install -r requirements.txt
pytest tests/ -v
```

Tests mock Pinecone and Redis so no external services are required.

---

## Using Ollama (local LLM)

Set the following in `.env`:

```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3
```

Embedding can still use SentenceTransformers locally (no API key needed).

---

## Production Considerations

- **CORS**: Restrict `allow_origins` in `app/main.py` to your frontend domain.
- **Auth**: Add OAuth2 / API-key middleware before deploying publicly.
- **BM25 at scale**: Replace the in-memory index with Elasticsearch for corpora > 1M chunks.
- **Rate limiting**: Add `slowapi` or API gateway throttling.
- **Monitoring**: Export Prometheus metrics from the `/metrics` endpoint (add `prometheus-fastapi-instrumentator`).
- **Secrets**: Use a vault (e.g. AWS Secrets Manager) instead of `.env` files in production.
