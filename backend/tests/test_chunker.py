"""Tests for the token-aware chunker."""

from __future__ import annotations

from app.rag.chunker import chunk_text


def test_basic_chunking():
    text = "This is sentence one. This is sentence two. This is sentence three. " * 20
    chunks = chunk_text(text, page_number=1, chunk_size=50, chunk_overlap=10)
    assert len(chunks) > 1
    for ch in chunks:
        assert ch.page_number == 1
        assert ch.text


def test_small_text_single_chunk():
    text = "Short text."
    chunks = chunk_text(text, page_number=1, chunk_size=100, chunk_overlap=10)
    assert len(chunks) == 1
    assert chunks[0].text == "Short text."


def test_empty_text():
    chunks = chunk_text("", page_number=None, chunk_size=100, chunk_overlap=10)
    # Empty text should produce no chunks (or one empty one depending on impl)
    assert len(chunks) <= 1
