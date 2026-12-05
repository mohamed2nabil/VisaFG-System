"""Read-only dashboard status routes (T9.1, T9.3, FR-030/FR-032).

Owner-scoped aggregation of request, task, agent, device, and notification status.
No secrets, passport values, or raw applicant identity data are returned (FR-032).

T9.3: Manual-action view for operator handoff guidance.
"""
from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from visafg.backend.api.deps import get_db, get_settings, require_owner
from visafg.backend.auth import Principal
from visafg.backend.models import Notification
from visafg.backend.services import dashboard
from visafg.backend.services.notifications import MANUAL_ACTION, serialize_notification
from visafg.common.config import Settings

router = APIRouter(prefix="/api/v1/dashboard", tags=["dashboard"])


@router.get("/overview")
def overview(
    session: Session = Depends(get_db),
    principal: Principal = Depends(require_owner),
) -> dict:
    return dashboard.overview(session)


@router.get("/requests/{request_id}")
def request_status(
    request_id: str,
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    principal: Principal = Depends(require_owner),
) -> dict:
    return dashboard.request_status(session, settings, request_id)


@router.get("/manual-actions")
def list_manual_actions(
    request_id: str | None = Query(default=None, description="Filter by request ID"),
    unread_only: bool = Query(default=False, description="Show only unread actions"),
    session: Session = Depends(get_db),
    principal: Principal = Depends(require_owner),
) -> dict:
    """List pending manual actions for operator handoff.

    Returns redacted notifications of kind 'manual_action' with timestamps,
    request reference, and action status. No OTP codes, passwords, or raw
    identity data is included (FR-032, NFR-005).
    """
    statement = select(Notification).where(Notification.kind == MANUAL_ACTION)
    if request_id:
        statement = statement.where(Notification.request_id == request_id)
    if unread_only:
        statement = statement.where(Notification.state == "unread")
    statement = statement.order_by(Notification.created_at.desc(), Notification.id.desc())
    rows = list(session.scalars(statement))
    return {
        "items": [serialize_notification(row) for row in rows],
        "count": len(rows),
        "generated_at": datetime.now(UTC).isoformat(),
    }
