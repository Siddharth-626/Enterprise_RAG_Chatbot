"""Feedback endpoint – log user ratings on answers."""

from __future__ import annotations

from fastapi import APIRouter, status

from app.models.schemas import FeedbackRequest, FeedbackResponse
from app.services.feedback_service import record_feedback

router = APIRouter(tags=["Feedback"])


@router.post(
    "/feedback",
    response_model=FeedbackResponse,
    status_code=status.HTTP_201_CREATED,
)
async def submit_feedback(request: FeedbackRequest) -> FeedbackResponse:
    """Submit feedback (rating) for a given question/answer pair."""
    return record_feedback(request)
