"""Redacted audit events (FR-012, NFR-005). Details are redacted before storage."""
from __future__ import annotations

from sqlalchemy.orm import Session

from visafg.backend.auth import Principal
from visafg.backend.models import AuditEvent
from visafg.common import crypto
from visafg.common.redaction import redact_mapping


def record(
    session: Session,
    *,
    actor: Principal,
    action: str,
    object_type: str,
    object_id: str | None = None,
    outcome: str = "success",
    correlation_id: str | None = None,
    details: dict | None = None,
) -> AuditEvent:
    event = AuditEvent(
        id=crypto.new_id(),
        actor_type=actor.kind,
        actor_id=actor.id,
        action=action,
        object_type=object_type,
        object_id=object_id,
        outcome=outcome,
        correlation_id=correlation_id,
        details=redact_mapping(details) if details else None,
    )
    session.add(event)
    return event
