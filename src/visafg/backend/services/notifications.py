"""Redacted, deduplicated notifications with local delivery state (FR-031/FR-032, D-025)."""
from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from visafg.backend import audit
from visafg.backend.auth import Principal
from visafg.backend.models import AvailabilitySighting, BookingRequest, Notification
from visafg.common import crypto
from visafg.common.errors import not_found
from visafg.common.redaction import scrub_text

AVAILABILITY = "availability_match"
MANUAL_ACTION = "manual_action"
TASK_FAILURE = "task_failure"
CHANNEL = "in_app"
UNREAD = "unread"
ACKNOWLEDGED = "acknowledged"


def create_notification(
    session: Session,
    *,
    kind: str,
    message: str,
    dedupe_key: str,
    request_id: str | None = None,
    actor: Principal,
    correlation_id: str | None = None,
) -> tuple[Notification, bool]:
    """Return the existing row for a duplicate key instead of creating noise."""
    existing = session.scalar(select(Notification).where(Notification.dedupe_key == dedupe_key))
    if existing is not None:
        return existing, False
    row = Notification(
        id=crypto.new_id(),
        kind=kind,
        request_id=request_id,
        dedupe_key=dedupe_key[:200],
        message=scrub_text(message)[:400],
        channel=CHANNEL,
        state=UNREAD,
    )
    session.add(row)
    session.flush()
    audit.record(
        session,
        actor=actor,
        action="notification.create",
        object_type="notification",
        object_id=row.id,
        correlation_id=correlation_id,
        details={"kind": kind, "request_id": request_id},
    )
    return row, True


def notify_sighting(
    session: Session,
    sighting: AvailabilitySighting,
    *,
    actor: Principal,
    correlation_id: str | None = None,
) -> tuple[Notification, bool]:
    message = (
        f"New {sighting.provider} availability {sighting.day.isoformat()} {sighting.at} "
        f"at {sighting.center} matches request {sighting.request_id[:8]}."
    )
    return create_notification(
        session,
        kind=AVAILABILITY,
        message=message,
        dedupe_key=f"availability:{sighting.id}",
        request_id=sighting.request_id,
        actor=actor,
        correlation_id=correlation_id,
    )


def notify_manual_action(
    session: Session,
    request: BookingRequest,
    *,
    code: str,
    actor: Principal,
    correlation_id: str | None = None,
) -> tuple[Notification, bool]:
    message = f"Request {request.id[:8]} needs manual action: {code} at {request.center}."
    return create_notification(
        session,
        kind=MANUAL_ACTION,
        message=message,
        dedupe_key=f"manual:{request.id}:{code}",
        request_id=request.id,
        actor=actor,
        correlation_id=correlation_id,
    )


def list_notifications(
    session: Session,
    *,
    state: str | None = None,
    kind: str | None = None,
    request_id: str | None = None,
) -> list[Notification]:
    statement = select(Notification)
    if state:
        statement = statement.where(Notification.state == state)
    if kind:
        statement = statement.where(Notification.kind == kind)
    if request_id:
        statement = statement.where(Notification.request_id == request_id)
    statement = statement.order_by(Notification.created_at, Notification.id)
    return list(session.scalars(statement))


def load_notification(session: Session, notification_id: str) -> Notification:
    row = session.get(Notification, notification_id)
    if row is None:
        raise not_found("Notification")
    return row


def acknowledge(
    session: Session,
    principal: Principal,
    row: Notification,
    *,
    correlation_id: str | None = None,
) -> Notification:
    if row.state == ACKNOWLEDGED:
        return row
    row.state = ACKNOWLEDGED
    row.acknowledged_at = datetime.now(UTC)
    session.flush()
    audit.record(
        session,
        actor=principal,
        action="notification.acknowledge",
        object_type="notification",
        object_id=row.id,
        correlation_id=correlation_id,
    )
    return row


def serialize_notification(row: Notification) -> dict:
    return {
        "id": row.id,
        "kind": row.kind,
        "request_id": row.request_id,
        "message": row.message,
        "channel": row.channel,
        "state": row.state,
        "acknowledged_at": _iso(row.acknowledged_at),
        "created_at": _iso(row.created_at),
        "updated_at": _iso(row.updated_at),
    }


def _iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.isoformat()
