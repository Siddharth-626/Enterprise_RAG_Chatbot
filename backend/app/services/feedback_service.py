"""Feedback service – records user feedback on answers."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from app.core.logging import get_logger
from app.models.schemas import FeedbackRequest, FeedbackResponse

logger = get_logger(__name__)


def record_feedback(req: FeedbackRequest) -> FeedbackResponse:
    """Persist feedback entry to Redis (list-based log)."""
    from app.utils.cache import get_redis_client

    feedback_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)

    entry = {
        "id": feedback_id,
        "question": req.question,
        "answer": req.answer,
        "rating": req.rating,
        "timestamp": now.isoformat(),
    }

    try:
        client = get_redis_client()
        client.rpush("rag:feedback", json.dumps(entry))
        logger.info("feedback_recorded", feedback_id=feedback_id, rating=req.rating)
    except Exception:
        # Fallback: log to structured logger so feedback is never lost
        logger.warning("feedback_redis_unavailable", entry=entry)

    return FeedbackResponse(id=feedback_id, recorded_at=now)
