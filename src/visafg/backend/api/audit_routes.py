"""Redacted audit view (FR-012, NFR-005)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from visafg.backend.api.deps import get_db, require_owner
from visafg.backend.auth import Principal
from visafg.backend.models import AuditEvent

router = APIRouter(prefix="/api/v1/audit-events", tags=["audit"])


def _serialize(event: AuditEvent) -> dict:
    return {
        "id": event.id,
        "actor_type": event.actor_type,
        "actor_id": event.actor_id,
        "action": event.action,
        "object_type": event.object_type,
        "object_id": event.object_id,
        "outcome": event.outcome,
        "correlation_id": event.correlation_id,
        "details": event.details,
        "created_at": event.created_at.isoformat(),
    }


@router.get("")
def list_audit_events(
    action: str | None = Query(default=None, description="Filter by audit action (e.g., request.transition, agent.stop_work)"),
    object_type: str | None = Query(default=None),
    object_id: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    session: Session = Depends(get_db),
    principal: Principal = Depends(require_owner),
) -> dict:
    statement = select(AuditEvent)
    if action:
        statement = statement.where(AuditEvent.action == action)
    if object_type:
        statement = statement.where(AuditEvent.object_type == object_type)
    if object_id:
        statement = statement.where(AuditEvent.object_id == object_id)
    statement = statement.order_by(AuditEvent.created_at.desc()).limit(limit)
    events = list(session.scalars(statement))
    return {"items": [_serialize(event) for event in events], "count": len(events)}
