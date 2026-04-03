"""Token-aware text chunker with configurable size and overlap."""

from __future__ import annotations

from dataclasses import dataclass

import tiktoken

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_enc = tiktoken.get_encoding("cl100k_base")


@dataclass
class TextChunk:
    text: str
    chunk_index: int
    page_number: int | None
    token_count: int


def _token_len(text: str) -> int:
    return len(_enc.encode(text))


def chunk_text(
    text: str,
    page_number: int | None = None,
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> list[TextChunk]:
    """Split *text* into token-bounded chunks with overlap.

    Uses sentence-level splitting where possible to avoid cutting mid-sentence.
    """
    settings = get_settings()
    chunk_size = chunk_size or settings.chunk_size
    chunk_overlap = chunk_overlap or settings.chunk_overlap

    # Split by sentences (rough heuristic: split on '. ', '.\n', '?\n', etc.)
    import re
    sentences = re.split(r"(?<=[.!?])\s+", text)

    chunks: list[TextChunk] = []
    current_tokens: list[str] = []
    current_len = 0
    idx = 0

    for sentence in sentences:
        s_len = _token_len(sentence)
        # If a single sentence exceeds chunk_size, force-split by tokens
        if s_len > chunk_size:
            # flush current buffer first
            if current_tokens:
                chunk_text_str = " ".join(current_tokens)
                chunks.append(TextChunk(
                    text=chunk_text_str,
                    chunk_index=idx,
                    page_number=page_number,
                    token_count=current_len,
                ))
                idx += 1
                # keep overlap
                current_tokens, current_len = _compute_overlap(current_tokens, chunk_overlap)

            tokens = _enc.encode(sentence)
            for start in range(0, len(tokens), chunk_size - chunk_overlap):
                segment = _enc.decode(tokens[start : start + chunk_size])
                chunks.append(TextChunk(
                    text=segment,
                    chunk_index=idx,
                    page_number=page_number,
                    token_count=min(chunk_size, len(tokens) - start),
                ))
                idx += 1
            current_tokens = []
            current_len = 0
            continue

        if current_len + s_len > chunk_size:
            chunk_text_str = " ".join(current_tokens)
            chunks.append(TextChunk(
                text=chunk_text_str,
                chunk_index=idx,
                page_number=page_number,
                token_count=current_len,
            ))
            idx += 1
            current_tokens, current_len = _compute_overlap(current_tokens, chunk_overlap)

        current_tokens.append(sentence)
        current_len += s_len

    if current_tokens:
        chunk_text_str = " ".join(current_tokens)
        chunks.append(TextChunk(
            text=chunk_text_str,
            chunk_index=idx,
            page_number=page_number,
            token_count=current_len,
        ))

    logger.debug("chunked_text", num_chunks=len(chunks), page=page_number)
    return chunks


def _compute_overlap(
    tokens_list: list[str], max_overlap_tokens: int
) -> tuple[list[str], int]:
    """Return the tail of *tokens_list* that fits within *max_overlap_tokens*."""
    overlap: list[str] = []
    overlap_len = 0
    for sentence in reversed(tokens_list):
        s_len = _token_len(sentence)
        if overlap_len + s_len > max_overlap_tokens:
            break
        overlap.insert(0, sentence)
        overlap_len += s_len
    return overlap, overlap_len
