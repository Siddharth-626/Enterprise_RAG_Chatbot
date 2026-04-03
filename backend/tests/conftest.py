"""Shared test fixtures."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="session")
def client():
    """Create a TestClient with mocked external dependencies."""
    from unittest.mock import MagicMock, patch

    # Mock external services so tests run without Pinecone/Redis
    with (
        patch("app.rag.vector_store.ensure_index"),
        patch("app.rag.vector_store.get_all_chunk_payloads", return_value=[]),
        patch("app.utils.cache.get_redis_client") as mock_redis,
    ):
        mock_redis_instance = MagicMock()
        mock_redis_instance.get.return_value = None
        mock_redis_instance.ping.return_value = True
        mock_redis.return_value = mock_redis_instance

        from app.main import app
        with TestClient(app) as tc:
            yield tc
