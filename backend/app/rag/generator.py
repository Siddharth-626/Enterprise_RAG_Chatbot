"""LLM answer generator with citation formatting."""

from __future__ import annotations

from typing import Any

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.schemas import Citation

logger = get_logger(__name__)

_SYSTEM_PROMPT = """You are an enterprise knowledge assistant.
Answer the user's question using ONLY the provided context chunks.
If the context does not contain enough information, say so clearly.

For every factual claim, add a citation in this exact format:
[Doc: <filename> | Page: <page_number>]

If no page number is available use "N/A" for the page.

Be concise, professional, and accurate."""


def build_context_block(chunks: list[dict[str, Any]]) -> str:
    parts: list[str] = []
    for i, chunk in enumerate(chunks, 1):
        filename = chunk.get("filename", "unknown")
        page = chunk.get("page_number", "N/A")
        text = chunk.get("text", "")
        parts.append(f"--- Chunk {i} [Doc: {filename} | Page: {page}] ---\n{text}")
    return "\n\n".join(parts)


def extract_citations(chunks: list[dict[str, Any]]) -> list[Citation]:
    return [
        Citation(
            document=c.get("filename", "unknown"),
            page=c.get("page_number"),
            chunk_text=c.get("text", "")[:300],
        )
        for c in chunks
    ]


# ── OpenAI generator ───────────────────────────────────────

def generate_answer_openai(question: str, chunks: list[dict[str, Any]]) -> str:
    from openai import OpenAI

    settings = get_settings()
    client = OpenAI(api_key=settings.openai_api_key)

    context = build_context_block(chunks)
    response = client.chat.completions.create(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
        ],
        temperature=0.2,
        max_tokens=1500,
    )
    return response.choices[0].message.content


# ── Ollama generator ───────────────────────────────────────

def generate_answer_ollama(question: str, chunks: list[dict[str, Any]]) -> str:
    import httpx

    settings = get_settings()
    context = build_context_block(chunks)

    resp = httpx.post(
        f"{settings.ollama_base_url}/api/chat",
        json={
            "model": settings.ollama_model,
            "messages": [
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
            ],
            "stream": False,
        },
        timeout=120.0,
    )
    resp.raise_for_status()
    return resp.json()["message"]["content"]


# ── Public interface ────────────────────────────────────────

def generate_answer(question: str, chunks: list[dict[str, Any]]) -> str:
    settings = get_settings()
    if settings.llm_provider == "ollama":
        return generate_answer_ollama(question, chunks)
    return generate_answer_openai(question, chunks)
