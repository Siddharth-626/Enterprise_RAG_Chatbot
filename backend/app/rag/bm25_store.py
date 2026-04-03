"""In-memory BM25 index for keyword search component of hybrid retrieval."""

from __future__ import annotations

import threading
from typing import Any

from rank_bm25 import BM25Okapi

from app.core.logging import get_logger

logger = get_logger(__name__)


class BM25Index:
    """Thread-safe BM25 index built over ingested chunk texts.

    Chunks are stored in-memory. On restart the index can be rebuilt from
    persisted vector metadata via `rebuild_from_payloads`.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._corpus_tokens: list[list[str]] = []
        self._payloads: list[dict[str, Any]] = []
        self._bm25: BM25Okapi | None = None

    @property
    def size(self) -> int:
        return len(self._payloads)

    # ── Mutation ────────────────────────────────────────────

    def add_chunks(self, payloads: list[dict[str, Any]]) -> None:
        with self._lock:
            for p in payloads:
                tokens = p["text"].lower().split()
                self._corpus_tokens.append(tokens)
                self._payloads.append(p)
            self._rebuild_bm25()
        logger.info("bm25_chunks_added", new=len(payloads), total=self.size)

    def remove_by_document_id(self, document_id: str) -> None:
        with self._lock:
            keep = [
                (tok, pay)
                for tok, pay in zip(self._corpus_tokens, self._payloads)
                if pay.get("document_id") != document_id
            ]
            if keep:
                self._corpus_tokens, self._payloads = map(list, zip(*keep))
            else:
                self._corpus_tokens, self._payloads = [], []
            self._rebuild_bm25()
        logger.info("bm25_chunks_removed", document_id=document_id, remaining=self.size)

    def rebuild_from_payloads(self, payloads: list[dict[str, Any]]) -> None:
        with self._lock:
            self._corpus_tokens = [p["text"].lower().split() for p in payloads]
            self._payloads = list(payloads)
            self._rebuild_bm25()
        logger.info("bm25_rebuilt", total=self.size)

    # ── Search ──────────────────────────────────────────────

    def search(self, query: str, top_k: int = 20) -> list[dict[str, Any]]:
        with self._lock:
            if self._bm25 is None or not self._payloads:
                return []
            tokens = query.lower().split()
            scores = self._bm25.get_scores(tokens)

        scored = sorted(
            zip(scores, self._payloads),
            key=lambda x: x[0],
            reverse=True,
        )[:top_k]
        return [{**pay, "_bm25_score": float(score)} for score, pay in scored if score > 0]

    # ── Internal ────────────────────────────────────────────

    def _rebuild_bm25(self) -> None:
        if self._corpus_tokens:
            self._bm25 = BM25Okapi(self._corpus_tokens)
        else:
            self._bm25 = None


# Module-level singleton
_bm25_index = BM25Index()


def get_bm25_index() -> BM25Index:
    return _bm25_index
