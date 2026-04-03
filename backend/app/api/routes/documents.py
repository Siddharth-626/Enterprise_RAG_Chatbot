"""Document upload, listing, and deletion endpoints."""

from __future__ import annotations

import asyncio
import json
from time import perf_counter
from uuid import uuid4

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.schemas import (
    DocumentDeleteResponse,
    DocumentListResponse,
    DocumentMetadata,
    DocumentUploadResponse,
    ErrorResponse,
)
from app.rag.parser import SUPPORTED_EXTENSIONS
from app.services.document_service import delete_document, list_documents, upload_document

logger = get_logger(__name__)
router = APIRouter(tags=["Documents"])


@router.post(
    "/upload-documents",
    response_model=list[DocumentUploadResponse],
    status_code=status.HTTP_201_CREATED,
    responses={400: {"model": ErrorResponse}, 504: {"model": ErrorResponse}},
)
async def upload_documents(
    files: list[UploadFile] = File(...),
    metadata: str = Form(default="{}"),
) -> list[DocumentUploadResponse]:
    """Upload one or more documents with optional metadata tags.

    `metadata` is a JSON string, e.g. `{"department": "finance", "year": "2024"}`.
    """
    settings = get_settings()
    request_id = str(uuid4())
    started_at = perf_counter()

    logger.info(
        "upload_request_started",
        request_id=request_id,
        files=len(files),
    )

    try:
        meta_dict = json.loads(metadata)
    except json.JSONDecodeError:
        logger.warning("upload_bad_metadata", request_id=request_id)
        raise HTTPException(status_code=400, detail="metadata must be valid JSON")

    doc_meta = DocumentMetadata(**meta_dict)
    results: list[DocumentUploadResponse] = []

    for file in files:
        # Extension check
        ext = "." + (file.filename or "").rsplit(".", 1)[-1].lower()
        if ext not in SUPPORTED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type '{ext}'. Supported: {sorted(SUPPORTED_EXTENSIONS)}",
            )

        content = await file.read()

        # Size check
        if len(content) > settings.max_upload_size_mb * 1024 * 1024:
            raise HTTPException(
                status_code=400,
                detail=f"File '{file.filename}' exceeds {settings.max_upload_size_mb} MB limit.",
            )

        try:
            logger.info(
                "upload_file_processing",
                request_id=request_id,
                filename=file.filename,
                size_bytes=len(content),
            )
            result = await asyncio.wait_for(
                run_in_threadpool(upload_document, content, file.filename or "unnamed", doc_meta),
                timeout=settings.upload_processing_timeout_seconds,
            )
        except ValueError as exc:
            logger.warning(
                "upload_file_validation_failed",
                request_id=request_id,
                filename=file.filename,
                reason=str(exc),
            )
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except asyncio.TimeoutError as exc:
            logger.error(
                "upload_file_timeout",
                request_id=request_id,
                filename=file.filename,
                timeout_seconds=settings.upload_processing_timeout_seconds,
            )
            raise HTTPException(
                status_code=504,
                detail=(
                    f"Upload processing timed out for '{file.filename}' "
                    f"after {settings.upload_processing_timeout_seconds} seconds."
                ),
            ) from exc
        except Exception as exc:
            logger.exception(
                "document_upload_failed",
                request_id=request_id,
                filename=file.filename,
                reason=str(exc),
            )
            raise HTTPException(
                status_code=500,
                detail=f"Failed to upload '{file.filename}'. Please try again.",
            ) from exc

        results.append(result)

    elapsed_seconds = round(perf_counter() - started_at, 3)
    logger.info(
        "upload_request_completed",
        request_id=request_id,
        files=len(results),
        elapsed_seconds=elapsed_seconds,
    )

    return results


@router.get("/documents", response_model=DocumentListResponse)
async def get_documents() -> DocumentListResponse:
    """List all ingested documents."""
    return list_documents()


@router.delete(
    "/documents/{document_id}",
    response_model=DocumentDeleteResponse,
    responses={404: {"model": ErrorResponse}},
)
async def remove_document(document_id: str) -> DocumentDeleteResponse:
    """Delete a document and all its chunks."""
    result = delete_document(document_id)
    if not result.deleted:
        raise HTTPException(status_code=404, detail=f"Document {document_id} not found.")
    return result
