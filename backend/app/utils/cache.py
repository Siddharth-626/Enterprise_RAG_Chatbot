"""Redis caching layer – caches RAG responses keyed by hash(question + filters)."""

from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from typing import Any

import redis

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


@lru_cache
def get_redis_client() -> redis.Redis:
    settings = get_settings()
    client = redis.Redis(
        host=settings.redis_host,
        port=settings.redis_port,
        db=settings.redis_db,
        decode_responses=True,
    )
    client.ping()
    logger.info("redis_connected", host=settings.redis_host, port=settings.redis_port)
    return client


def _cache_key(question: str, filters: dict[str, Any] | None = None) -> str:
    raw = json.dumps({"q": question, "f": filters or {}}, sort_keys=True)
    return f"rag:cache:{hashlib.sha256(raw.encode()).hexdigest()}"


def get_cached_response(question: str, filters: dict[str, Any] | None = None) -> str | None:
    try:
        client = get_redis_client()
        key = _cache_key(question, filters)
        data = client.get(key)
        if data:
            logger.debug("cache_hit", key=key)
        return data
    except redis.ConnectionError:
        logger.warning("redis_unavailable_on_get")
        return None


def set_cached_response(
    question: str,
    filters: dict[str, Any] | None,
    response_json: str,
) -> None:
    try:
        settings = get_settings()
        client = get_redis_client()
        key = _cache_key(question, filters)
        client.setex(key, settings.cache_ttl_seconds, response_json)
        logger.debug("cache_set", key=key, ttl=settings.cache_ttl_seconds)
    except redis.ConnectionError:
        logger.warning("redis_unavailable_on_set")
