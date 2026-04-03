"""Centralised application configuration loaded from environment variables."""

from pathlib import Path
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── App ──
    app_name: str = "Enterprise Knowledge Assistant"
    app_version: str = "1.0.0"
    debug: bool = False
    log_level: str = "INFO"

    # ── OpenAI ──
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    llm_provider: str = "openai"  # "openai" | "ollama"

    # ── Ollama ──
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3"

    # ── Embedding ──
    embedding_provider: str = "sentence-transformers"  # "sentence-transformers" | "openai"
    embedding_model: str = "all-MiniLM-L6-v2"
    embedding_dimension: int = 384
    openai_embedding_model: str = "text-embedding-3-small"
    openai_embedding_dimension: int = 1536

    # ── Pinecone ──
    pinecone_api_key: str = ""
    pinecone_index_name: str = "enterprise-docs"
    pinecone_namespace: str = "__default__"
    pinecone_cloud: str = "aws"
    pinecone_region: str = "us-east-1"

    # ── Redis ──
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    cache_ttl_seconds: int = 3600

    # ── Chunking ──
    chunk_size: int = 800
    chunk_overlap: int = 150

    # ── Retrieval ──
    retrieval_top_k: int = 20
    rerank_top_n: int = 5
    dense_weight: float = 0.7
    keyword_weight: float = 0.3

    # ── Reranker ──
    reranker_model: str = "BAAI/bge-reranker-large"
    enable_reranker: bool = False

    # ── Upload ──
    upload_dir: str = "./uploads"
    max_upload_size_mb: int = 50
    upload_processing_timeout_seconds: int = 180

    @property
    def effective_embedding_dimension(self) -> int:
        if self.embedding_provider == "openai":
            return self.openai_embedding_dimension
        return self.embedding_dimension

    @property
    def upload_path(self) -> Path:
        p = Path(self.upload_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p


@lru_cache
def get_settings() -> Settings:
    return Settings()
