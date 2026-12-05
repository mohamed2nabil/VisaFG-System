"""Grouping preview and batch creation (FR-004–FR-007, US-002)."""
from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from visafg.backend import audit
from visafg.backend.auth import Principal
from visafg.backend.models import (
    Applicant,
    BookingRequest,
    DatePreference,
    Person,
    RequestBatch,
    RequestBatchMember,
    RequestStatus,
)
from visafg.backend.services.common import (
    ensure_unique_person_ids,
    fetch_people,
    validate_group_size,
)
from visafg.common import crypto
from visafg.common.errors import invalid


def split_groups(person_ids: list[str], group_size: int) -> list[list[str]]:
    """Preserve selection order; the final remainder group keeps whatever is left."""
    validate_group_size(group_size)
    ensure_unique_person_ids(person_ids)
    if not person_ids:
        raise invalid("Select at least one person.", "EMPTY_SELECTION")
    return [person_ids[start : start + group_size] for start in range(0, len(person_ids), group_size)]


def preview_groups(session: Session, person_ids: list[str], group_size: int) -> list[list[Person]]:
    groups = split_groups(person_ids, group_size)
    people = fetch_people(session, person_ids)
    by_id = {person.id: person for person in people}
    return [[by_id[person_id] for person_id in group] for group in groups]


def _parse_date_preference(value: str, preferred_date: date | None) -> DatePreference:
    try:
        preference = DatePreference(value)
    except ValueError:
        raise invalid(f"Unknown date preference '{value}'.", "INVALID_DATE_PREFERENCE") from None
    if preference is DatePreference.CHOSEN_DATE and preferred_date is None:
        raise invalid("A chosen-date request needs a date.", "MISSING_PREFERRED_DATE")
    return preference


def create_batch(
    session: Session,
    data_key: bytes,
    principal: Principal,
    *,
    person_ids: list[str],
    group_size: int,
    center: str,
    idempotency_key: str,
    date_preference: str = DatePreference.ANY_AVAILABLE.value,
    preferred_date: date | None = None,
    label: str | None = None,
    correlation_id: str | None = None,
) -> tuple[RequestBatch, list[BookingRequest], bool]:
    """Create linked requests, or return the existing batch for a repeated key.

    Returns ``(batch, requests, created_now)``.
    """
    if not idempotency_key.strip():
        raise invalid("An idempotency key is required.", "MISSING_IDEMPOTENCY_KEY")
    existing = session.scalar(
        select(RequestBatch).where(RequestBatch.idempotency_key == idempotency_key.strip())
    )
    if existing is not None:
        return existing, list(existing.requests), False

    center = center.strip()
    if not center:
        raise invalid("A center/city is required.", "MISSING_CENTER")
    preference = _parse_date_preference(date_preference, preferred_date)
    groups = split_groups(person_ids, group_size)
    fetch_people(session, person_ids)  # validates existence and archived state

    batch = RequestBatch(
        id=crypto.new_id(),
        label=label,
        group_size=group_size,
        idempotency_key=idempotency_key.strip(),
    )
    session.add(batch)
    requests: list[BookingRequest] = []
    position = 0
    for index, group in enumerate(groups, start=1):
        request = BookingRequest(
            id=crypto.new_id(),
            batch_id=batch.id,
            label=f"{label} #{index}" if label else f"Group {index}",
            center=center,
            date_preference=preference.value,
            preferred_date=preferred_date if preference is DatePreference.CHOSEN_DATE else None,
            status=RequestStatus.DRAFT.value,
        )
        session.add(request)
        requests.append(request)
        for applicant_position, person_id in enumerate(group, start=1):
            session.add(
                Applicant(
                    id=crypto.new_id(),
                    request_id=request.id,
                    person_id=person_id,
                    position=applicant_position,
                )
            )
            position += 1
            session.add(
                RequestBatchMember(
                    id=crypto.new_id(),
                    batch_id=batch.id,
                    person_id=person_id,
                    position=position,
                    booking_request_id=request.id,
                )
            )
    session.flush()
    audit.record(
        session,
        actor=principal,
        action="batch.create",
        object_type="request_batch",
        object_id=batch.id,
        correlation_id=correlation_id,
        details={
            "group_size": group_size,
            "people": len(person_ids),
            "requests": len(requests),
        },
    )
    return batch, requests, True


def cancel_batch(
    session: Session,
    principal: Principal,
    batch: RequestBatch,
    *,
    correlation_id: str | None = None,
) -> RequestBatch:
    from visafg.backend.request_state import assert_transition

    batch.status = "cancelled"
    for request in batch.requests:
        if request.status not in (RequestStatus.COMPLETED.value, RequestStatus.CANCELLED.value):
            assert_transition(RequestStatus(request.status), RequestStatus.CANCELLED)
            request.status = RequestStatus.CANCELLED.value
    session.flush()
    audit.record(
        session,
        actor=principal,
        action="batch.cancel",
        object_type="request_batch",
        object_id=batch.id,
        correlation_id=correlation_id,
    )
    return batch


def load_batch(session: Session, batch_id: str) -> RequestBatch | None:
    return session.get(RequestBatch, batch_id)
