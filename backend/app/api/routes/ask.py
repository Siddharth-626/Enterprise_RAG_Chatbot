"""Question-answering endpoint with caching."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.core.logging import get_logger
from app.models.schemas import AskRequest, AskResponse
from app.rag.pipeline import answer_question
from app.utils.cache import get_cached_response, set_cached_response

logger = get_logger(__name__)
router = APIRouter(tags=["Ask"])


@router.post("/ask", response_model=AskResponse)
async def ask(request: AskRequest) -> AskResponse:
    """Ask a question against the ingested knowledge base."""

    # 1. Check cache
    cached = get_cached_response(request.question, request.filters)
    if cached:
        try:
            logger.info("ask_cache_hit", question_preview=request.question[:80])
            resp = AskResponse.model_validate_json(cached)
            resp.cached = True
            return resp
        except Exception as exc:
            logger.warning(
                "ask_cache_parse_failed",
                question_preview=request.question[:80],
                reason=str(exc),
            )

    # 2. Run RAG pipeline
    try:
        response = answer_question(
            question=request.question,
            filters=request.filters or None,
            top_k=request.top_k,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("ask_failed", question_preview=request.question[:80], reason=str(exc))
        raise HTTPException(
            status_code=500,
            detail="Failed to generate an answer. Please try again.",
        ) from exc

    # 3. Cache the result
    set_cached_response(
        request.question,
        request.filters,
        response.model_dump_json(),
    )

    return response
