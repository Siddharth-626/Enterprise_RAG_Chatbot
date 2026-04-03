"""Pinecone vector-store integration: upsert, search, delete."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from time import monotonic, sleep
from typing import Any, Iterable

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.schemas import ChunkPayload

logger = get_logger(__name__)


@lru_cache
def get_pinecone_client() -> Any:
    try:
        from pinecone import Pinecone
    except Exception:
        try:
            from pinecone.pinecone import Pinecone
        except Exception as exc:
            raise RuntimeError(
                "Failed to import Pinecone SDK. Ensure 'pinecone>=5.4' is installed "
                "and remove deprecated plugin packages like 'pinecone-plugin-inference'."
            ) from exc

    settings = get_settings()
    if not settings.pinecone_api_key:
        raise RuntimeError(
            "PINECONE_API_KEY is required to use Pinecone."
        )

    client = Pinecone(api_key=settings.pinecone_api_key)
    logger.info("pinecone_client_initialized", index=settings.pinecone_index_name)
    return client


@lru_cache
def get_pinecone_index():
    settings = get_settings()
    client = get_pinecone_client()
    return client.Index(settings.pinecone_index_name)


def ensure_index() -> None:
    """Create the Pinecone index if it does not exist."""
    try:
        from pinecone import ServerlessSpec
    except Exception:
        try:
            from pinecone.db_control.models import ServerlessSpec
        except Exception as exc:
            raise RuntimeError(
                "Failed to import Pinecone ServerlessSpec. Ensure 'pinecone>=5.4' is installed "
                "and remove deprecated plugin packages like 'pinecone-plugin-inference'."
            ) from exc

    settings = get_settings()
    client = get_pinecone_client()

    existing_names = _list_index_names(client)
    if settings.pinecone_index_name not in existing_names:
        client.create_index(
            name=settings.pinecone_index_name,
            dimension=settings.effective_embedding_dimension,
            metric="cosine",
            spec=ServerlessSpec(
                cloud=settings.pinecone_cloud,
                region=settings.pinecone_region,
            ),
        )
        logger.info(
            "pinecone_index_created",
            index=settings.pinecone_index_name,
            dimension=settings.effective_embedding_dimension,
            cloud=settings.pinecone_cloud,
            region=settings.pinecone_region,
        )

    _wait_until_index_ready(client, settings.pinecone_index_name)
    logger.info("pinecone_index_ready", index=settings.pinecone_index_name)


def upsert_chunks(
    chunks: list[ChunkPayload],
    vectors: list[list[float]],
) -> None:
    settings = get_settings()
    index = get_pinecone_index()

    records = [
        {
            "id": chunk.chunk_id,
            "values": vector,
            "metadata": _serialize_metadata_for_pinecone(chunk.model_dump()),
        }
        for chunk, vector in zip(chunks, vectors)
    ]

    index.upsert(vectors=records, namespace=settings.pinecone_namespace)
    logger.info(
        "upserted_chunks",
        count=len(records),
        namespace=settings.pinecone_namespace,
    )


def search_vectors(
    query_vector: list[float],
    top_k: int,
    filters: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Dense vector search in Pinecone, optionally filtered by metadata."""
    settings = get_settings()
    index = get_pinecone_index()

    pinecone_filter = _build_filter(filters) if filters else None

    result = index.query(
        vector=query_vector,
        top_k=top_k,
        namespace=settings.pinecone_namespace,
        include_metadata=True,
        filter=pinecone_filter,
    )

    output: list[dict[str, Any]] = []
    for match in _extract_matches(result):
        metadata = _extract_metadata(match)
        output.append({**metadata, "_score": _extract_score(match)})

    return output


def delete_by_document_id(document_id: str) -> int:
    """Delete all chunks belonging to a document.

    Pinecone's delete-by-filter operation does not return exact deleted counts,
    so this returns `1` when any matching chunk exists and was deleted.
    """
    settings = get_settings()
    index = get_pinecone_index()

    exists = _document_exists(index, document_id)
    if not exists:
        return 0

    index.delete(
        namespace=settings.pinecone_namespace,
        filter={"document_id": {"$eq": document_id}},
    )
    logger.info("deleted_chunks", document_id=document_id, count=1)
    return 1


def get_all_chunk_payloads() -> list[dict[str, Any]]:
    """Read all vector metadata payloads from Pinecone namespace."""
    settings = get_settings()
    index = get_pinecone_index()
    all_ids = _list_all_vector_ids(index, settings.pinecone_namespace)

    if not all_ids:
        return []

    payloads: list[dict[str, Any]] = []
    for batch_ids in _chunked(all_ids, 200):
        fetched = index.fetch(ids=batch_ids, namespace=settings.pinecone_namespace)
        for vector_id, vector_data in _extract_fetched_vectors(fetched).items():
            metadata = _extract_metadata(vector_data)
            if not metadata:
                continue
            metadata.setdefault("chunk_id", vector_id)
            payloads.append(metadata)

    return payloads


def get_all_document_ids() -> list[dict[str, Any]]:
    """Return unique document metadata from stored chunk payloads."""
    docs_map: dict[str, dict[str, Any]] = {}
    for payload in get_all_chunk_payloads():
        doc_id = payload.get("document_id")
        if doc_id and doc_id not in docs_map:
            docs_map[doc_id] = payload
    return list(docs_map.values())


# ── helpers ─────────────────────────────────────────────────

def _list_index_names(client: Any) -> set[str]:
    raw = client.list_indexes()

    if hasattr(raw, "names") and callable(raw.names):
        return {str(name) for name in raw.names()}

    if isinstance(raw, dict):
        indexes = raw.get("indexes") or raw.get("data") or []
        names = {
            str(item["name"])
            for item in indexes
            if isinstance(item, dict) and item.get("name")
        }
        return names

    names: set[str] = set()
    for item in raw or []:
        if isinstance(item, str):
            names.add(item)
            continue

        if isinstance(item, dict) and item.get("name"):
            names.add(str(item["name"]))
            continue

        item_name = getattr(item, "name", None)
        if item_name:
            names.add(str(item_name))

    return names


def _wait_until_index_ready(
    client: Any,
    index_name: str,
    timeout_seconds: float = 90,
    poll_seconds: float = 1,
) -> None:
    deadline = monotonic() + timeout_seconds

    while monotonic() < deadline:
        described = client.describe_index(index_name)
        status = _extract_status(described)
        if status.get("ready") is True:
            return
        sleep(poll_seconds)

    raise TimeoutError(f"Pinecone index '{index_name}' was not ready in time.")


def _extract_status(index_description: Any) -> dict[str, Any]:
    if isinstance(index_description, dict):
        status = index_description.get("status")
        if isinstance(status, dict):
            return status

    status_obj = getattr(index_description, "status", None)
    if isinstance(status_obj, dict):
        return status_obj

    if status_obj is not None:
        status_ready = getattr(status_obj, "ready", None)
        if status_ready is not None:
            return {"ready": bool(status_ready)}

    ready = getattr(index_description, "ready", None)
    if ready is not None:
        return {"ready": bool(ready)}

    return {}


def _document_exists(index: Any, document_id: str) -> bool:
    settings = get_settings()
    probe_vector = [0.0] * settings.effective_embedding_dimension

    response = index.query(
        vector=probe_vector,
        top_k=1,
        namespace=settings.pinecone_namespace,
        include_metadata=False,
        filter={"document_id": {"$eq": document_id}},
    )
    return len(_extract_matches(response)) > 0


def _extract_matches(query_result: Any) -> list[Any]:
    if isinstance(query_result, dict):
        matches = query_result.get("matches")
        return list(matches) if isinstance(matches, list) else []

    matches = getattr(query_result, "matches", None)
    if matches is None:
        return []

    return list(matches)


def _extract_metadata(item: Any) -> dict[str, Any]:
    metadata: dict[str, Any]

    if isinstance(item, dict):
        raw_metadata = item.get("metadata")
        metadata = raw_metadata if isinstance(raw_metadata, dict) else {}
        return _normalize_metadata_for_app(metadata)

    metadata_obj = getattr(item, "metadata", None)
    if isinstance(metadata_obj, dict):
        return _normalize_metadata_for_app(metadata_obj)

    if hasattr(metadata_obj, "to_dict") and callable(metadata_obj.to_dict):
        converted = metadata_obj.to_dict()
        if isinstance(converted, dict):
            return _normalize_metadata_for_app(converted)

    return {}


def _extract_score(item: Any) -> float:
    if isinstance(item, dict):
        score = item.get("score", 0.0)
    else:
        score = getattr(item, "score", 0.0)

    try:
        return float(score)
    except (TypeError, ValueError):
        return 0.0


def _list_all_vector_ids(index: Any, namespace: str) -> list[str]:
    ids: list[str] = []

    if hasattr(index, "list") and callable(index.list):
        try:
            for page in index.list(namespace=namespace):
                ids.extend(_extract_ids_from_list_page(page))
            return ids
        except Exception:
            logger.warning("pinecone_list_fallback", method="list")

    if hasattr(index, "list_paginated") and callable(index.list_paginated):
        pagination_token: str | None = None

        while True:
            kwargs: dict[str, Any] = {
                "namespace": namespace,
                "limit": 100,
            }
            if pagination_token:
                kwargs["pagination_token"] = pagination_token

            page = index.list_paginated(**kwargs)
            ids.extend(_extract_ids_from_list_page(page))
            pagination_token = _extract_pagination_token(page)
            if not pagination_token:
                break

    return ids


def _extract_ids_from_list_page(page: Any) -> list[str]:
    if page is None:
        return []

    if isinstance(page, list):
        return [
            str(item if isinstance(item, str) else item.get("id"))
            for item in page
            if (isinstance(item, str) and item) or (isinstance(item, dict) and item.get("id"))
        ]

    if isinstance(page, dict):
        vectors = page.get("vectors")
        if isinstance(vectors, list):
            return [str(item["id"]) for item in vectors if isinstance(item, dict) and item.get("id")]

        ids = page.get("ids")
        if isinstance(ids, list):
            return [str(item) for item in ids if item]

    vectors_attr = getattr(page, "vectors", None)
    if isinstance(vectors_attr, list):
        extracted: list[str] = []
        for item in vectors_attr:
            if isinstance(item, str):
                extracted.append(item)
            elif isinstance(item, dict) and item.get("id"):
                extracted.append(str(item["id"]))
            else:
                item_id = getattr(item, "id", None)
                if item_id:
                    extracted.append(str(item_id))
        return extracted

    ids_attr = getattr(page, "ids", None)
    if isinstance(ids_attr, list):
        return [str(item) for item in ids_attr if item]

    return []


def _extract_pagination_token(page: Any) -> str | None:
    if isinstance(page, dict):
        pagination = page.get("pagination")
        if isinstance(pagination, dict):
            token = pagination.get("next") or pagination.get("next_page_token")
            if token:
                return str(token)
        token = page.get("pagination_token")
        if token:
            return str(token)

    pagination_obj = getattr(page, "pagination", None)
    if isinstance(pagination_obj, dict):
        token = pagination_obj.get("next") or pagination_obj.get("next_page_token")
        if token:
            return str(token)

    if pagination_obj is not None:
        for attr in ("next", "next_page_token", "token"):
            token = getattr(pagination_obj, attr, None)
            if token:
                return str(token)

    for attr in ("pagination_token", "next", "next_page_token"):
        token = getattr(page, attr, None)
        if token:
            return str(token)

    return None


def _extract_fetched_vectors(fetch_result: Any) -> dict[str, Any]:
    if isinstance(fetch_result, dict):
        vectors = fetch_result.get("vectors")
        if isinstance(vectors, dict):
            return vectors
        return {}

    vectors_attr = getattr(fetch_result, "vectors", None)
    if isinstance(vectors_attr, dict):
        return vectors_attr

    return {}


def _build_filter(filters: dict[str, Any]) -> dict[str, Any] | None:
    output: dict[str, Any] = {}

    for key, value in filters.items():
        if value is None:
            continue

        if key == "custom_tags" and isinstance(value, dict):
            for tag_key, tag_value in value.items():
                if tag_value is None:
                    continue
                output[f"tag_{_safe_tag_key(str(tag_key))}"] = {"$eq": str(tag_value)}
            continue

        if isinstance(value, dict):
            output[key] = value
        else:
            output[key] = {"$eq": value}

    return output or None


def _chunked(items: list[str], size: int) -> Iterable[list[str]]:
    for idx in range(0, len(items), size):
        yield items[idx: idx + size]


def _serialize_metadata_for_pinecone(metadata: dict[str, Any]) -> dict[str, Any]:
    """Convert payload metadata to Pinecone-compatible scalar fields."""
    out: dict[str, Any] = {}

    for key, value in metadata.items():
        if value is None:
            continue

        if key == "custom_tags" and isinstance(value, dict):
            normalized_tags = {
                str(tag_key): str(tag_value)
                for tag_key, tag_value in value.items()
                if tag_value is not None
            }
            out["custom_tags_json"] = json.dumps(normalized_tags, ensure_ascii=True)
            for tag_key, tag_value in normalized_tags.items():
                out[f"tag_{_safe_tag_key(tag_key)}"] = tag_value
            continue

        if isinstance(value, (str, int, float, bool)):
            out[key] = value
            continue

        if isinstance(value, list):
            out[key] = [str(v) for v in value]
            continue

        if isinstance(value, dict):
            out[f"{key}_json"] = json.dumps(value, ensure_ascii=True, default=str)
            continue

        out[key] = str(value)

    return out


def _normalize_metadata_for_app(metadata: dict[str, Any]) -> dict[str, Any]:
    """Reconstruct app-level metadata fields from Pinecone-compatible payload."""
    out = dict(metadata)
    custom_tags: dict[str, str] = {}

    raw_json = out.pop("custom_tags_json", None)
    if isinstance(raw_json, str) and raw_json:
        try:
            parsed = json.loads(raw_json)
            if isinstance(parsed, dict):
                for key, value in parsed.items():
                    custom_tags[str(key)] = str(value)
        except json.JSONDecodeError:
            pass

    tag_keys = [key for key in out.keys() if key.startswith("tag_")]
    for tag_key in tag_keys:
        tag_name = tag_key[4:]
        tag_value = out.pop(tag_key)
        if tag_value is None:
            continue
        custom_tags[tag_name] = str(tag_value)

    raw_custom_tags = out.get("custom_tags")
    if isinstance(raw_custom_tags, dict):
        for key, value in raw_custom_tags.items():
            if value is not None:
                custom_tags[str(key)] = str(value)
    elif isinstance(raw_custom_tags, str) and raw_custom_tags:
        try:
            parsed_tags = json.loads(raw_custom_tags)
            if isinstance(parsed_tags, dict):
                for key, value in parsed_tags.items():
                    if value is not None:
                        custom_tags[str(key)] = str(value)
        except json.JSONDecodeError:
            pass

    out["custom_tags"] = custom_tags
    return out


def _safe_tag_key(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_]+", "_", value).strip("_").lower()
    return cleaned or "tag"
