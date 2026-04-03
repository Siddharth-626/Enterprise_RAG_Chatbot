"""Hybrid search: merge dense vector + keyword (BM25) results with weighted scoring."""

from __future__ import annotations

from typing import Any

from app.core.config import get_settings
from app.core.logging import get_logger
from app.rag.bm25_store import get_bm25_index
from app.rag.embedder import get_embedder
from app.rag.vector_store import search_vectors

logger = get_logger(__name__)


def hybrid_search(
    query: str,
    top_k: int | None = None,
    filters: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Run dense + BM25 search and merge results by weighted Reciprocal Rank Fusion (RRF)."""
    settings = get_settings()
    top_k = top_k or settings.retrieval_top_k

    # 1. Dense search
    embedder = get_embedder()
    query_vector = embedder.embed([query])[0]
    dense_results = search_vectors(query_vector, top_k=top_k, filters=filters)

    # 2. BM25 keyword search
    bm25_results = get_bm25_index().search(query, top_k=top_k)

    # 3. Reciprocal Rank Fusion
    merged = _reciprocal_rank_fusion(
        dense_results,
        bm25_results,
        dense_weight=settings.dense_weight,
        keyword_weight=settings.keyword_weight,
        k=60,  # standard RRF constant
    )

    logger.info(
        "hybrid_search_complete",
        query_preview=query[:80],
        dense_hits=len(dense_results),
        bm25_hits=len(bm25_results),
        merged=len(merged),
    )
    return merged[:top_k]


def _reciprocal_rank_fusion(
    dense: list[dict],
    keyword: list[dict],
    dense_weight: float,
    keyword_weight: float,
    k: int = 60,
) -> list[dict]:
    """Merge two ranked lists using weighted RRF scores."""
    scores: dict[str, float] = {}
    payload_map: dict[str, dict] = {}

    for rank, item in enumerate(dense):
        cid = item.get("chunk_id", str(rank))
        scores[cid] = scores.get(cid, 0.0) + dense_weight / (k + rank + 1)
        payload_map[cid] = item

    for rank, item in enumerate(keyword):
        cid = item.get("chunk_id", str(rank))
        scores[cid] = scores.get(cid, 0.0) + keyword_weight / (k + rank + 1)
        if cid not in payload_map:
            payload_map[cid] = item

    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    return [{**payload_map[cid], "_rrf_score": score} for cid, score in ranked]
