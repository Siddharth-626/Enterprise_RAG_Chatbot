"""FastAPI application entry-point."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import get_settings
from app.core.logging import get_logger, setup_logging
from app.rag.bm25_store import get_bm25_index
from app.rag.vector_store import ensure_index, get_all_chunk_payloads

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle hook."""
    setup_logging()
    settings = get_settings()
    logger.info("starting", app=settings.app_name, version=settings.app_version)

    # Ensure Pinecone index exists
    ensure_index()

    # Rebuild BM25 index from existing Pinecone metadata
    try:
        all_payloads = get_all_chunk_payloads()
        if all_payloads:
            get_bm25_index().rebuild_from_payloads(all_payloads)
    except Exception as exc:
        logger.warning("bm25_rebuild_skipped", reason=f"pinecone may not be ready: {exc}")

    yield

    logger.info("shutting_down")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        lifespan=lifespan,
    )

    # CORS – restrict in production
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router)
    return app


app = create_app()
