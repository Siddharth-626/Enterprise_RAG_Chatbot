# Enterprise RAG Chatbot

This repository contains a full-stack Retrieval-Augmented Generation (RAG) app:

- `backend/` - FastAPI API for document ingestion, retrieval, answer generation, and feedback logging
- `Frontend'/` - Next.js frontend for upload, chat, dashboard, and document management

## 1) Prerequisites

For all setups:

- Python 3.11+
- Node.js 18+
- npm

For Docker setup:

- Docker Desktop (with Docker Compose)

For non-Docker backend setup:

- Redis running locally (service install) or on another host

## 2) Environment Files

The project ships environment templates that should be committed and versioned:

- `backend/.env.example`
- `Frontend'/.env.example`

Create runtime env files from those templates:

Windows PowerShell:

```powershell
Copy-Item backend/.env.example backend/.env
Copy-Item "Frontend'/.env.example" "Frontend'/.env.local"
```

macOS/Linux:

```bash
cp backend/.env.example backend/.env
cp "Frontend'/.env.example" "Frontend'/.env.local"
```

Minimum required values to run:

- In `backend/.env`: `OPENAI_API_KEY`, `PINECONE_API_KEY`, `PINECONE_INDEX_NAME`
- In `Frontend'/.env.local`: `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000`

## 3) Run With Docker

This repo includes Docker for backend + Redis in `backend/docker-compose.yml`.
Frontend runs locally with Next.js.

1. Configure backend env:

```powershell
Copy-Item backend/.env.example backend/.env
```

2. Edit `backend/.env` and set real values (OpenAI/Pinecone).

3. Start backend + Redis:

```powershell
Set-Location backend
docker compose up --build -d
```

4. Verify backend:

- API docs: `http://localhost:8000/docs`

5. Start frontend:

```powershell
Set-Location "../Frontend'"
npm install
npm run dev
```

6. Open frontend:

- App UI: `http://localhost:3000`

Stop Docker services:

```powershell
Set-Location ../backend
docker compose down
```

## 4) Run Without Docker

This mode runs backend, Redis, and frontend directly on your machine.

1. Start Redis locally on `localhost:6379`.

2. Configure backend env:

```powershell
Copy-Item backend/.env.example backend/.env
```

3. Create and activate Python virtual environment:

```powershell
Set-Location backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

4. Start backend:

```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

5. Configure and start frontend:

```powershell
Set-Location "../Frontend'"
Copy-Item .env.example .env.local
npm install
npm run dev
```

6. Open the app:

- Frontend: `http://localhost:3000`
- Backend docs: `http://localhost:8000/docs`

## 5) Step-by-Step: How the App Works

### 5.1 Backend startup sequence

1. `app/main.py` creates FastAPI app and CORS middleware.
2. Startup lifespan hook initializes logging.
3. Pinecone index is ensured.
4. Existing chunk payloads are loaded and BM25 index is rebuilt.

### 5.2 Document upload flow (`POST /upload-documents`)

1. Route validates file extension and metadata JSON.
2. Route enforces file size/time limits from settings.
3. `document_service.upload_document()` calls `pipeline.ingest_document()`.
4. Pipeline parses files (`parser.py`) into pages.
5. Pages are chunked (`chunker.py`) using token-aware splitting.
6. Chunks are embedded (`embedder.py`).
7. Vectors + metadata are upserted to Pinecone (`vector_store.py`).
8. BM25 in-memory index is updated (`bm25_store.py`).
9. API returns document id, filename, timestamp, and metadata.

### 5.3 Question flow (`POST /ask`)

1. Request is checked in Redis cache (`utils/cache.py`).
2. On miss, `pipeline.answer_question()` runs.
3. `hybrid_search.py` merges dense retrieval + BM25 via RRF.
4. Optional reranking (`reranker.py`) is applied if enabled.
5. `generator.py` calls OpenAI/Ollama to generate final answer.
6. Citations are extracted from selected chunks.
7. Response is cached and returned to client.

### 5.4 Feedback flow (`POST /feedback`)

1. Frontend sends question/answer/rating.
2. Backend stores feedback entry in Redis list `rag:feedback`.
3. If Redis is unavailable, feedback still gets logged.

### 5.5 Frontend page flow

1. `app/dashboard/page.tsx` shows usage and document stats.
2. `app/upload/page.tsx` uploads files and metadata.
3. `app/chat/page.tsx` sends ask requests and shows citations.
4. `app/documents/page.tsx` lists/deletes uploaded docs.
5. API calls are centralized in `Frontend'/lib/api.ts`.

## 6) Main Config Knobs (Backend)

From `backend/.env`:

- Retrieval: `RETRIEVAL_TOP_K`, `RERANK_TOP_N`, `DENSE_WEIGHT`, `KEYWORD_WEIGHT`
- Reranking: `ENABLE_RERANKER`, `RERANKER_MODEL`
- Chunking: `CHUNK_SIZE`, `CHUNK_OVERLAP`
- Providers: `LLM_PROVIDER`, `EMBEDDING_PROVIDER`

Tip: keep `ENABLE_RERANKER=false` for faster cold starts unless you specifically need cross-encoder reranking.

## 7) Useful Links

- Backend API docs: `http://localhost:8000/docs`
- Backend README: `backend/README.md`
- Frontend README: `Frontend'/README.md`
