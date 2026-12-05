"""Booking-request lifecycle routes (FR-009–FR-015)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from visafg.backend.api.deps import correlation_id, get_db, get_settings, require_owner
from visafg.backend.api.schemas import (
    ApplicantAddIn,
    DuplicateIn,
    RequestCreateIn,
    RequestUpdateIn,
    TransitionIn,
)
from visafg.backend.auth import Principal
from visafg.backend.services import requests as request_service
from visafg.backend.services.common import serialize_request
from visafg.common.config import Settings

router = APIRouter(prefix="/api/v1/requests", tags=["requests"])


@router.post("")
def create_request(
    payload: RequestCreateIn,
    response: Response,
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    principal: Principal = Depends(require_owner),
    cid: str | None = Depends(correlation_id),
) -> dict:
    request, created = request_service.create_request(
        session,
        settings.data_key,
        principal,
        center=payload.center,
        applicants=[item.model_dump() for item in payload.applicants],
        idempotency_key=payload.idempotency_key,
        date_preference=payload.date_preference,
        preferred_date=payload.preferred_date,
        label=payload.label,
        correlation_id=cid,
    )
    response.status_code = 201 if created else 200
    return {"created": created, "request": serialize_request(request, settings.data_key)}


@router.get("")
def list_requests(
    status: str | None = Query(default=None),
    batch_id: str | None = Query(default=None),
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    principal: Principal = Depends(require_owner),
) -> dict:
    requests = request_service.list_requests(session, status=status, batch_id=batch_id)
    return {
        "items": [serialize_request(request, settings.data_key) for request in requests],
        "count": len(requests),
    }


@router.get("/{request_id}")
def get_request(
    request_id: str,
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    principal: Principal = Depends(require_owner),
) -> dict:
    request = request_service.load_request(session, request_id)
    return serialize_request(request, settings.data_key)


@router.patch("/{request_id}")
def update_request(
    request_id: str,
    payload: RequestUpdateIn,
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    principal: Principal = Depends(require_owner),
    cid: str | None = Depends(correlation_id),
) -> dict:
    request = request_service.load_request(session, request_id)
    changes = payload.model_dump(exclude_unset=True)
    request_service.update_request(session, principal, request, changes, correlation_id=cid)
    return serialize_request(request, settings.data_key)


@router.post("/{request_id}/transition")
def transition_request(
    request_id: str,
    payload: TransitionIn,
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    principal: Principal = Depends(require_owner),
    cid: str | None = Depends(correlation_id),
) -> dict:
    request = request_service.load_request(session, request_id)
    request_service.transition_request(
        session, principal, request, payload.to, reason=payload.reason, correlation_id=cid
    )
    return serialize_request(request, settings.data_key)


@router.post("/{request_id}/pause")
def pause_request(
    request_id: str,
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    principal: Principal = Depends(require_owner),
    cid: str | None = Depends(correlation_id),
) -> dict:
    request = request_service.load_request(session, request_id)
    # Idempotent: pausing an already-paused request is a no-op, not an error (T9.2).
    if request.status != "paused":
        request_service.transition_request(session, principal, request, "paused", correlation_id=cid)
    return serialize_request(request, settings.data_key)


@router.post("/{request_id}/resume")
def resume_request(
    request_id: str,
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    principal: Principal = Depends(require_owner),
    cid: str | None = Depends(correlation_id),
) -> dict:
    request = request_service.load_request(session, request_id)
    if request.status != "ready":
        request_service.transition_request(session, principal, request, "ready", correlation_id=cid)
    return serialize_request(request, settings.data_key)


@router.post("/{request_id}/cancel")
def cancel_request(
    request_id: str,
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    principal: Principal = Depends(require_owner),
    cid: str | None = Depends(correlation_id),
) -> dict:
    request = request_service.load_request(session, request_id)
    # Idempotent: cancelling an already-cancelled request keeps its history and is a no-op.
    if request.status != "cancelled":
        request_service.transition_request(session, principal, request, "cancelled", correlation_id=cid)
    return serialize_request(request, settings.data_key)


@router.post("/{request_id}/applicants")
def add_applicant(
    request_id: str,
    payload: ApplicantAddIn,
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    principal: Principal = Depends(require_owner),
    cid: str | None = Depends(correlation_id),
) -> dict:
    request = request_service.load_request(session, request_id)
    request_service.add_applicant(
        session, principal, request, person_id=payload.person_id, role=payload.role, correlation_id=cid
    )
    session.refresh(request)
    return serialize_request(request, settings.data_key)


@router.delete("/{request_id}/applicants/{person_id}")
def remove_applicant(
    request_id: str,
    person_id: str,
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    principal: Principal = Depends(require_owner),
    cid: str | None = Depends(correlation_id),
) -> dict:
    request = request_service.load_request(session, request_id)
    request_service.remove_applicant(session, principal, request, person_id, correlation_id=cid)
    session.refresh(request)
    return serialize_request(request, settings.data_key)


@router.post("/{request_id}/duplicate")
def duplicate_request(
    request_id: str,
    payload: DuplicateIn,
    response: Response,
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    principal: Principal = Depends(require_owner),
    cid: str | None = Depends(correlation_id),
) -> dict:
    request = request_service.load_request(session, request_id)
    copy = request_service.duplicate_request(
        session, settings.data_key, principal, request, label=payload.label, correlation_id=cid
    )
    response.status_code = 201
    return serialize_request(copy, settings.data_key)


@router.delete("/{request_id}")
def delete_request(
    request_id: str,
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    principal: Principal = Depends(require_owner),
    cid: str | None = Depends(correlation_id),
) -> dict:
    """Permanently delete a request and all its data (FR-002).

    Only requests in terminal states (cancelled, completed, failed, needs_manual) can be deleted.
    """
    request = request_service.load_request(session, request_id)
    request_service.delete_request(session, principal, request, correlation_id=cid)
    return {"deleted": True, "request_id": request_id}
