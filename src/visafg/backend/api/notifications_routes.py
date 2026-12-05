"""Redacted in-dashboard notification feed and acknowledgement (T7.4)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from visafg.backend.api.deps import correlation_id, get_db, require_owner
from visafg.backend.auth import Principal
from visafg.backend.services import notifications as notification_service

router = APIRouter(prefix="/api/v1/notifications", tags=["notifications"])


@router.get("")
def list_notifications(
    state: str | None = Query(default=None),
    kind: str | None = Query(default=None),
    request_id: str | None = Query(default=None),
    session: Session = Depends(get_db),
    principal: Principal = Depends(require_owner),
) -> dict:
    rows = notification_service.list_notifications(
        session, state=state, kind=kind, request_id=request_id
    )
    return {
        "items": [notification_service.serialize_notification(row) for row in rows],
        "count": len(rows),
    }


@router.post("/{notification_id}/acknowledge")
def acknowledge_notification(
    notification_id: str,
    session: Session = Depends(get_db),
    principal: Principal = Depends(require_owner),
    cid: str | None = Depends(correlation_id),
) -> dict:
    row = notification_service.load_notification(session, notification_id)
    row = notification_service.acknowledge(
        session, principal, row, correlation_id=cid
    )
    return notification_service.serialize_notification(row)
