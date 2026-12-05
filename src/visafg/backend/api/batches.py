"""Grouping preview and batch creation (FR-005–FR-007, US-002)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from visafg.backend.api.deps import correlation_id, get_db, get_settings, require_owner
from visafg.backend.api.schemas import BatchCreateIn, BatchPreviewIn
from visafg.backend.auth import Principal
from visafg.backend.services import batches as batch_service
from visafg.backend.services.common import serialize_person, serialize_request
from visafg.common.config import Settings
from visafg.common.errors import not_found

router = APIRouter(prefix="/api/v1/request-batches", tags=["request-batches"])


@router.post("/preview")
def preview_batch(
    payload: BatchPreviewIn,
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    principal: Principal = Depends(require_owner),
) -> dict:
    groups = batch_service.preview_groups(session, payload.person_ids, payload.group_size)
    return {
        "group_size": payload.group_size,
        "total_people": len(payload.person_ids),
        "groups": [
            [serialize_person(person, settings.data_key) for person in group] for group in groups
        ],
    }


@router.post("")
def create_batch(
    payload: BatchCreateIn,
    response: Response,
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    principal: Principal = Depends(require_owner),
    cid: str | None = Depends(correlation_id),
) -> dict:
    batch, requests, created = batch_service.create_batch(
        session,
        settings.data_key,
        principal,
        person_ids=payload.person_ids,
        group_size=payload.group_size,
        center=payload.center,
        idempotency_key=payload.idempotency_key,
        date_preference=payload.date_preference,
        preferred_date=payload.preferred_date,
        label=payload.label,
        correlation_id=cid,
    )
    response.status_code = 201 if created else 200
    return {
        "created": created,
        "batch": {
            "id": batch.id,
            "label": batch.label,
            "group_size": batch.group_size,
            "status": batch.status,
            "created_at": batch.created_at.isoformat(),
        },
        "requests": [serialize_request(request, settings.data_key) for request in requests],
    }


@router.get("/{batch_id}")
def get_batch(
    batch_id: str,
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    principal: Principal = Depends(require_owner),
) -> dict:
    batch = batch_service.load_batch(session, batch_id)
    if batch is None:
        raise not_found("Batch")
    return {
        "batch": {
            "id": batch.id,
            "label": batch.label,
            "group_size": batch.group_size,
            "status": batch.status,
            "created_at": batch.created_at.isoformat(),
        },
        "requests": [serialize_request(request, settings.data_key) for request in batch.requests],
    }
