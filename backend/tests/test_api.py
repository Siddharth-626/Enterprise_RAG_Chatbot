"""Smoke tests for API endpoints."""

from __future__ import annotations

import asyncio
import io
from unittest.mock import MagicMock, patch

import pytest


def test_health(client):
    """The app should be reachable."""
    resp = client.get("/docs")
    assert resp.status_code == 200


def test_upload_unsupported_file(client):
    """Uploading an unsupported extension should return 400."""
    file = io.BytesIO(b"some data")
    resp = client.post(
        "/upload-documents",
        files=[("files", ("test.csv", file, "text/csv"))],
    )
    assert resp.status_code == 400
    assert "Unsupported" in resp.json()["detail"]


def test_upload_bad_metadata(client):
    """Non-JSON metadata should return 400."""
    file = io.BytesIO(b"hello world")
    resp = client.post(
        "/upload-documents",
        files=[("files", ("test.txt", file, "text/plain"))],
        data={"metadata": "not-json"},
    )
    assert resp.status_code == 400


@patch("app.api.routes.documents.upload_document")
def test_upload_txt(mock_upload, client):
    """A valid .txt upload should call the pipeline and return 201."""
    from datetime import datetime, timezone
    from app.models.schemas import DocumentMetadata, DocumentUploadResponse

    mock_upload.return_value = DocumentUploadResponse(
        document_id="abc-123",
        filename="test.txt",
        num_chunks=3,
        upload_timestamp=datetime.now(timezone.utc),
        metadata=DocumentMetadata(),
    )

    file = io.BytesIO(b"Hello world. This is a test document.")
    resp = client.post(
        "/upload-documents",
        files=[("files", ("test.txt", file, "text/plain"))],
    )
    assert resp.status_code == 201
    data = resp.json()
    assert len(data) == 1
    assert data[0]["filename"] == "test.txt"


async def _timeout_without_leak(coro, timeout):
    close = getattr(coro, "close", None)
    if callable(close):
        close()
    raise asyncio.TimeoutError


@patch("app.api.routes.documents.asyncio.wait_for", side_effect=_timeout_without_leak)
@patch("app.api.routes.documents.run_in_threadpool", autospec=True)
def test_upload_timeout_returns_504(_mock_threadpool, _mock_wait_for, client):
    """Timed-out document processing should return 504 with a useful message."""
    file = io.BytesIO(b"Hello world. This is a test document.")
    resp = client.post(
        "/upload-documents",
        files=[("files", ("test.txt", file, "text/plain"))],
    )

    assert resp.status_code == 504
    assert "timed out" in resp.json()["detail"].lower()


def test_ask_without_cache(client):
    """POST /ask should invoke the RAG pipeline when cache misses."""
    from app.models.schemas import AskResponse, Citation

    mock_response = AskResponse(
        answer="The answer is 42.",
        citations=[Citation(document="guide.pdf", page=7, chunk_text="...")],
    )

    with patch("app.api.routes.ask.answer_question", return_value=mock_response):
        resp = client.post("/ask", json={"question": "What is the meaning of life?"})

    assert resp.status_code == 200
    body = resp.json()
    assert "42" in body["answer"]
    assert len(body["citations"]) == 1


def test_feedback_endpoint(client):
    """POST /feedback should accept valid feedback."""
    with patch("app.api.routes.feedback.record_feedback") as mock_rec:
        from datetime import datetime, timezone
        from app.models.schemas import FeedbackResponse

        mock_rec.return_value = FeedbackResponse(
            id="fb-123", recorded_at=datetime.now(timezone.utc)
        )

        resp = client.post("/feedback", json={
            "question": "What is RAG?",
            "answer": "Retrieval Augmented Generation",
            "rating": 5,
        })

    assert resp.status_code == 201
    assert resp.json()["id"] == "fb-123"
