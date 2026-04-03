"""Document service – orchestrates upload, listing, and deletion."""

from __future__ import annotations

from typing import Any

from app.core.logging import get_logger
from app.models.schemas import (
    DocumentDeleteResponse,
    DocumentListItem,
    DocumentListResponse,
    DocumentMetadata,
    DocumentUploadResponse,
)
from app.rag.bm25_store import get_bm25_index
from app.rag.pipeline import ingest_document
from app.rag.vector_store import delete_by_document_id, get_all_document_ids

logger = get_logger(__name__)


def upload_document(
    content: bytes,
    filename: str,
    metadata: DocumentMetadata,
) -> DocumentUploadResponse:
    return ingest_document(content, filename, metadata)


def list_documents() -> DocumentListResponse:
    raw: list[dict[str, Any]] = get_all_document_ids()
    items = []
    for r in raw:
        items.append(DocumentListItem(
            document_id=r["document_id"],
            filename=r["filename"],
            num_chunks=0,  # lightweight listing; chunk count determined at ingestion
            upload_timestamp=r["upload_timestamp"],
            metadata=DocumentMetadata(
                department=r.get("department"),
                year=r.get("year"),
                custom_tags=r.get("custom_tags", {}),
            ),
        ))
    return DocumentListResponse(documents=items, total=len(items))


def delete_document(document_id: str) -> DocumentDeleteResponse:
    count = delete_by_document_id(document_id)
    get_bm25_index().remove_by_document_id(document_id)
    logger.info("document_deleted", document_id=document_id, chunks_removed=count)
    return DocumentDeleteResponse(document_id=document_id, deleted=count > 0)
