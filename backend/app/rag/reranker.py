"""Cross-encoder reranker – reorders candidate chunks by relevance to the query."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class CrossEncoderReranker:
    def __init__(self, model_name: str) -> None:
        from sentence_transformers import CrossEncoder

        self._model = CrossEncoder(model_name)
        logger.info("loaded_cross_encoder", model=model_name)

    def rerank(
        self, query: str, candidates: list[dict[str, Any]], top_n: int
    ) -> list[dict[str, Any]]:
        if not candidates:
            return []

        pairs = [(query, c["text"]) for c in candidates]
        scores = self._model.predict(pairs).tolist()

        for candidate, score in zip(candidates, scores):
            candidate["_rerank_score"] = score

        ranked = sorted(candidates, key=lambda x: x["_rerank_score"], reverse=True)
        logger.info(
            "reranked",
            candidates=len(candidates),
            returned=min(top_n, len(ranked)),
        )
        return ranked[:top_n]


@lru_cache
def get_reranker() -> CrossEncoderReranker:
    settings = get_settings()
    return CrossEncoderReranker(settings.reranker_model)
