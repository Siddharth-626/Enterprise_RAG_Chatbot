"""High-level RAG pipeline: ingest documents and answer questions."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.schemas import (
    AskResponse,
    ChunkPayload,
    Citation,
    DocumentMetadata,
    DocumentUploadResponse,
)
from app.rag.bm25_store import get_bm25_index
from app.rag.chunker import TextChunk, chunk_text
from app.rag.embedder import get_embedder
from app.rag.generator import extract_citations, generate_answer
from app.rag.hybrid_search import hybrid_search
from app.rag.parser import ParsedDocument, parse_document
from app.rag.reranker import get_reranker
from app.rag.vector_store import upsert_chunks

logger = get_logger(__name__)


# ── Document Ingestion ──────────────────────────────────────

def ingest_document(
    content: bytes,
    filename: str,
    metadata: DocumentMetadata,
) -> DocumentUploadResponse:
    """Parse → chunk → embed → store a single document."""
    document_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)

    # 1. Parse
    parsed: ParsedDocument = parse_document(content, filename)

    # 2. Chunk (per page)
    all_chunks: list[TextChunk] = []
    for page in parsed.pages:
        page_chunks = chunk_text(page.text, page_number=page.page_number)
        all_chunks.extend(page_chunks)

    if not all_chunks:
        raise ValueError(f"Document '{filename}' produced no text chunks.")

    # 3. Build payloads
    chunk_payloads: list[ChunkPayload] = []
    for ch in all_chunks:
        chunk_payloads.append(ChunkPayload(
            document_id=document_id,
            filename=filename,
            page_number=ch.page_number,
            chunk_index=ch.chunk_index,
            text=ch.text,
            upload_timestamp=now.isoformat(),
            department=metadata.department,
            year=metadata.year,
            custom_tags=metadata.custom_tags,
        ))

    # 4. Embed
    texts = [cp.text for cp in chunk_payloads]
    embedder = get_embedder()
    vectors = embedder.embed(texts)

    # 5. Upsert to vector store
    upsert_chunks(chunk_payloads, vectors)

    # 6. Update BM25 index
    get_bm25_index().add_chunks([cp.model_dump() for cp in chunk_payloads])

    logger.info(
        "document_ingested",
        document_id=document_id,
        filename=filename,
        chunks=len(chunk_payloads),
    )

    return DocumentUploadResponse(
        document_id=document_id,
        filename=filename,
        num_chunks=len(chunk_payloads),
        upload_timestamp=now,
        metadata=metadata,
    )


# ── Question Answering ─────────────────────────────────────

def answer_question(
    question: str,
    filters: dict[str, Any] | None = None,
    top_k: int | None = None,
) -> AskResponse:
    """Retrieve → Rerank → Generate an answer with citations."""
    settings = get_settings()
    top_k = top_k or settings.rerank_top_n

    # 1. Hybrid search (returns top settings.retrieval_top_k results)
    candidates = hybrid_search(question, filters=filters)

    if not candidates:
        return AskResponse(answer="No relevant documents found.", citations=[])

    # 2. Rerank → top N
    if settings.enable_reranker:
        try:
            reranker = get_reranker()
            top_chunks = reranker.rerank(question, candidates, top_n=top_k)
        except Exception as exc:
            logger.warning("rerank_failed_fallback", reason=str(exc))
            top_chunks = candidates[:top_k]
    else:
        logger.info("reranker_disabled", top_k=top_k)
        top_chunks = candidates[:top_k]

    # 3. Generate answer
    try:
        answer_text = generate_answer(question, top_chunks)
    except Exception as exc:
        logger.warning("generation_failed_fallback", reason=str(exc))
        answer_text = _extractive_fallback_answer(top_chunks)

    # 4. Extract citations
    citations: list[Citation] = extract_citations(top_chunks)

    logger.info("question_answered", question_preview=question[:80])

    return AskResponse(answer=answer_text, citations=citations)


def _extractive_fallback_answer(chunks: list[dict[str, Any]]) -> str:
    """Fallback answer when the configured LLM is unavailable."""
    if not chunks:
        return "No relevant documents found."

    lines = [
        "The language model is currently unavailable. Here are the most relevant passages:",
    ]

    for idx, chunk in enumerate(chunks[:3], start=1):
        filename = chunk.get("filename", "unknown")
        page = chunk.get("page_number") if chunk.get("page_number") is not None else "N/A"
        snippet = " ".join(str(chunk.get("text", "")).split())[:320]
        lines.append(f"{idx}. [{filename} | Page {page}] {snippet}")

    return "\n".join(lines)
