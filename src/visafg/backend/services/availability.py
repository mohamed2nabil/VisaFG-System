"""Availability normalization, matching, deduplication, and history (FR-018, US-005)."""
from __future__ import annotations

from datetime import UTC, date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from visafg.backend import audit
from visafg.backend.auth import Principal
from visafg.backend.models import AvailabilitySighting, BookingRequest, DatePreference, RequestStatus
from visafg.backend.services import notifications
from visafg.backend.services.requests import transition_request
from visafg.common import crypto
from visafg.common.errors import invalid
from visafg.common.normalization import (
    normalize_center,
    normalize_day,
    normalize_text,
    normalize_time,
    slot_key,
)

MATCH_STATES = frozenset(
    {
        RequestStatus.READY.value,
        RequestStatus.MONITORING.value,
        RequestStatus.QUEUED.value,
        RequestStatus.RUNNING.value,
    }
)
MANUAL_STOP_CODES = frozenset(
    {
        "PROVIDER_CHALLENGE",
        "RATE_LIMITED",
        "PROVIDER_NOT_CONFIGURED",
        "FIELD_AMBIGUOUS",
        "UNCERTAIN_OUTCOME",
        "MANUAL_ACTION_REQUIRED",
    }
)


def _normalize_slot(slot: dict) -> dict:
    try:
        day = normalize_day(str(slot["day"]))
        at = normalize_time(str(slot["at"]))
    except (KeyError, ValueError):
        raise invalid("A slot needs a valid ISO day and HH:MM time.", "INVALID_SLOT") from None
    kind = normalize_text(str(slot.get("kind") or "appointment")) or "appointment"
    return {"day": day, "at": at, "kind": kind}


def _matches_preference(request: BookingRequest, day: str) -> bool:
    if request.date_preference == DatePreference.ANY_AVAILABLE.value:
        return True
    preferred = request.preferred_date.isoformat() if request.preferred_date else None
    return preferred == day


def matching_requests(
    session: Session, *, center: str, days: set[str] | None = None
) -> list[BookingRequest]:
    key = normalize_center(center)
    candidates = session.scalars(
        select(BookingRequest).where(BookingRequest.status.in_(MATCH_STATES))
    )
    matched = []
    for request in candidates:
        if normalize_center(request.center) != key:
            continue
        if days and not any(_matches_preference(request, day) for day in days):
            continue
        matched.append(request)
    return matched


def record_observation(
    session: Session,
    principal: Principal,
    *,
    provider: str,
    center: str,
    slots: list[dict],
    source: str,
    observed_at: datetime | None = None,
    correlation_id: str | None = None,
) -> tuple[list[AvailabilitySighting], list[str]]:
    provider = provider.strip()
    center = center.strip()
    if not provider or not center:
        raise invalid("A provider and center are required.", "INVALID_OBSERVATION")
    normalized = {}
    for slot in slots:
        clean = _normalize_slot(slot)
        normalized[slot_key(provider, center, clean["day"], clean["at"], clean["kind"])] = clean
    if not normalized:
        return [], []

    requests = matching_requests(session, center=center, days={item["day"] for item in normalized.values()})
    if not requests:
        return [], []

    request_ids = [request.id for request in requests]
    keys = list(normalized)
    existing = {
        (row.request_id, row.slot_key)
        for row in session.execute(
            select(AvailabilitySighting).where(
                AvailabilitySighting.request_id.in_(request_ids),
                AvailabilitySighting.slot_key.in_(keys),
            )
        ).scalars()
    }

    moment = observed_at or datetime.now(UTC)
    created: list[AvailabilitySighting] = []
    for request in requests:
        for key, clean in normalized.items():
            if (request.id, key) in existing:
                continue
            if not _matches_preference(request, clean["day"]):
                continue
            sighting = AvailabilitySighting(
                id=crypto.new_id(),
                request_id=request.id,
                provider=provider[:60],
                center=center[:120],
                slot_key=key,
                day=date.fromisoformat(clean["day"]),
                at=clean["at"],
                kind=clean["kind"][:40],
                source=source[:80],
                observed_at=moment,
            )
            session.add(sighting)
            created.append(sighting)

    if created:
        session.flush()
        for sighting in created:
            notifications.notify_sighting(
                session,
                sighting,
                actor=principal,
                correlation_id=correlation_id,
            )
        audit.record(
            session,
            actor=principal,
            action="availability.observe",
            object_type="availability_sighting",
            object_id=None,
            correlation_id=correlation_id,
            details={
                "provider": provider,
                "center": center,
                "created": len(created),
                "requests": len({sighting.request_id for sighting in created}),
            },
        )
    return created, [request.id for request in requests]


def apply_stop_condition(
    session: Session,
    principal: Principal,
    *,
    center: str,
    code: str,
    reason: str | None = None,
    correlation_id: str | None = None,
) -> list[BookingRequest]:
    if code not in MANUAL_STOP_CODES:
        raise invalid(f"Unknown manual stop condition '{code}'.", "UNKNOWN_STOP_CONDITION")
    stopped = []
    for request in matching_requests(session, center=center):
        if request.status == RequestStatus.NEEDS_MANUAL.value:
            stopped.append(request)
        else:
            transition_request(
                session,
                principal,
                request,
                RequestStatus.NEEDS_MANUAL.value,
                reason=f"{code}: {reason}" if reason else code,
                correlation_id=correlation_id,
            )
            stopped.append(request)
        notifications.notify_manual_action(
            session,
            request,
            code=code,
            actor=principal,
            correlation_id=correlation_id,
        )
    audit.record(
        session,
        actor=principal,
        action="availability.stop",
        object_type="booking_request",
        object_id=None,
        outcome="manual",
        correlation_id=correlation_id,
        details={"code": code, "center": center, "requests": len(stopped)},
    )
    return stopped


def list_sightings(
    session: Session,
    *,
    request_id: str | None = None,
    center: str | None = None,
    day: date | None = None,
) -> list[AvailabilitySighting]:
    statement = select(AvailabilitySighting)
    if request_id:
        statement = statement.where(AvailabilitySighting.request_id == request_id)
    if center:
        statement = statement.where(AvailabilitySighting.center == center.strip())
    if day:
        statement = statement.where(AvailabilitySighting.day == day)
    statement = statement.order_by(
        AvailabilitySighting.observed_at, AvailabilitySighting.id
    )
    return list(session.scalars(statement))


def serialize_sighting(sighting: AvailabilitySighting) -> dict:
    return {
        "id": sighting.id,
        "request_id": sighting.request_id,
        "provider": sighting.provider,
        "center": sighting.center,
        "slot_key": sighting.slot_key,
        "day": sighting.day.isoformat(),
        "at": sighting.at,
        "kind": sighting.kind,
        "source": sighting.source,
        "observed_at": sighting.observed_at.isoformat(),
        "created_at": sighting.created_at.isoformat(),
    }
