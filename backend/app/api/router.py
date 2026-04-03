"""Central API router – collects all sub-routers."""

from fastapi import APIRouter

from app.api.routes import ask, documents, feedback

api_router = APIRouter()
api_router.include_router(documents.router)
api_router.include_router(ask.router)
api_router.include_router(feedback.router)
