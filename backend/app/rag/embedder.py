"""Embedding provider abstraction – SentenceTransformers or OpenAI."""

from __future__ import annotations

from functools import lru_cache

import numpy as np

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class EmbeddingProvider:
    """Thin wrapper so the rest of the codebase is provider-agnostic."""

    def embed(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError


class SentenceTransformerEmbedder(EmbeddingProvider):
    def __init__(self, model_name: str) -> None:
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(model_name)
        logger.info("loaded_sentence_transformer", model=model_name)

    def embed(self, texts: list[str]) -> list[list[float]]:
        embeddings: np.ndarray = self._model.encode(texts, show_progress_bar=False)
        return embeddings.tolist()


class OpenAIEmbedder(EmbeddingProvider):
    def __init__(self, model_name: str) -> None:
        from openai import OpenAI

        settings = get_settings()
        self._client = OpenAI(api_key=settings.openai_api_key)
        self._model = model_name
        logger.info("initialized_openai_embedder", model=model_name)

    def embed(self, texts: list[str]) -> list[list[float]]:
        resp = self._client.embeddings.create(input=texts, model=self._model)
        return [d.embedding for d in resp.data]


@lru_cache
def get_embedder() -> EmbeddingProvider:
    settings = get_settings()
    if settings.embedding_provider == "openai":
        return OpenAIEmbedder(settings.openai_embedding_model)
    return SentenceTransformerEmbedder(settings.embedding_model)
