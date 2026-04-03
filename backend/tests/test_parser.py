"""Tests for the document parser module."""

from __future__ import annotations

import pytest

from app.rag.parser import parse_document, SUPPORTED_EXTENSIONS


def test_parse_txt():
    content = b"Hello, this is a test document.\nWith multiple lines."
    doc = parse_document(content, "test.txt")
    assert doc.filename == "test.txt"
    assert len(doc.pages) == 1
    assert "Hello" in doc.pages[0].text


def test_parse_markdown():
    content = b"# Title\n\nSome **bold** text and a paragraph."
    doc = parse_document(content, "readme.md")
    assert doc.filename == "readme.md"
    assert len(doc.pages) == 1
    assert "Title" in doc.pages[0].text


def test_unsupported_extension():
    with pytest.raises(ValueError, match="Unsupported"):
        parse_document(b"data", "file.xlsx")


def test_supported_extensions():
    assert ".pdf" in SUPPORTED_EXTENSIONS
    assert ".docx" in SUPPORTED_EXTENSIONS
    assert ".txt" in SUPPORTED_EXTENSIONS
    assert ".md" in SUPPORTED_EXTENSIONS
