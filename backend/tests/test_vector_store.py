"""Tests for Pinecone metadata serialization helpers."""

from __future__ import annotations

from app.rag.vector_store import (
    _build_filter,
    _normalize_metadata_for_app,
    _serialize_metadata_for_pinecone,
)


def test_serialize_metadata_custom_tags_are_flattened() -> None:
    raw = {
        "document_id": "doc-1",
        "filename": "notes.txt",
        "department": None,
        "custom_tags": {"project": "apollo", "quarter": "q2"},
    }

    serialized = _serialize_metadata_for_pinecone(raw)

    assert serialized["document_id"] == "doc-1"
    assert serialized["filename"] == "notes.txt"
    assert "department" not in serialized
    assert "custom_tags" not in serialized
    assert serialized["tag_project"] == "apollo"
    assert serialized["tag_quarter"] == "q2"
    assert "custom_tags_json" in serialized


def test_normalize_metadata_rebuilds_custom_tags() -> None:
    stored = {
        "document_id": "doc-1",
        "filename": "notes.txt",
        "custom_tags_json": '{"project": "apollo"}',
        "tag_team": "platform",
    }

    normalized = _normalize_metadata_for_app(stored)

    assert normalized["document_id"] == "doc-1"
    assert normalized["filename"] == "notes.txt"
    assert normalized["custom_tags"] == {
        "project": "apollo",
        "team": "platform",
    }
    assert "custom_tags_json" not in normalized
    assert "tag_team" not in normalized


def test_build_filter_expands_custom_tags() -> None:
    filter_query = _build_filter(
        {
            "department": "engineering",
            "custom_tags": {"project": "apollo"},
        }
    )

    assert filter_query == {
        "department": {"$eq": "engineering"},
        "tag_project": {"$eq": "apollo"},
    }
