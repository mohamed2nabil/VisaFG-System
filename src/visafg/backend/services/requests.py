"""Booking-request lifecycle: create, edit, transitions, applicants, duplicate (FR-009–FR-015)."""
from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from visafg.backend import audit
from visafg.backend.auth import Principal
from visafg.backend.models import Applicant, BookingRequest, DatePreference, RequestStatus
from visafg.backend.request_state import assert_transition, parse_status
from visafg.backend.services.common import (
    MAX_APPLICANTS,
    fetch_people,
    get_person,
    serialize_request,
    validate_applicant_count,
)
from visafg.backend.services.tasks import cancel_open_tasks
from visafg.common import crypto
from visafg.common.errors import conflict, invalid, not_found

UPDATE_FIELDS = ("label", "center", "date_preference", "preferred_date")
STOP_WORK_STATES = frozenset(
    {
        RequestStatus.PAUSED.value,
        RequestStatus.CANCELLED.value,
        RequestStatus.COMPLETED.value,
        RequestStatus.FAILED.value,
        RequestStatus.NEEDS_MANUAL.value,
        RequestStatus.WAITING_MANUAL.value,
    }
)


def _date_preference(value: str, preferred_date: date | None) -> DatePreference:
    try:
        preference = DatePreference(value)
    except ValueError:
        raise invalid(f"Unknown date preference '{value}'.", "INVALID_DATE_PREFERENCE") from None
    if preference is DatePreference.CHOSEN_DATE and preferred_date is None:
        raise invalid("A chosen-date request needs a date.", "MISSING_PREFERRED_DATE")
    return preference


def _build_applicants(session: Session, request_id: str, applicants: list[dict]) -> None:
    validate_applicant_count(len(applicants))
    person_ids = [item["person_id"] for item in applicants]
    fetch_people(session, person_ids)  # validates uniqueness, existence, archived state
    for position, item in enumerate(applicants, start=1):
        session.add(
            Applicant(
                id=crypto.new_id(),
                request_id=request_id,
                person_id=item["person_id"],
                position=position,
                role=item.get("role"),
            )
        )


def create_request(
    session: Session,
    data_key: bytes,
    principal: Principal,
    *,
    center: str,
    applicants: list[dict],
    idempotency_key: str,
    date_preference: str = DatePreference.ANY_AVAILABLE.value,
    preferred_date: date | None = None,
    label: str | None = None,
    correlation_id: str | None = None,
) -> tuple[BookingRequest, bool]:
    if not idempotency_key.strip():
        raise invalid("An idempotency key is required.", "MISSING_IDEMPOTENCY_KEY")
    existing = session.scalar(
        select(BookingRequest).where(BookingRequest.idempotency_key == idempotency_key.strip())
    )
    if existing is not None:
        return existing, False

    center = center.strip()
    if not center:
        raise invalid("A center/city is required.", "MISSING_CENTER")
    preference = _date_preference(date_preference, preferred_date)
    request = BookingRequest(
        id=crypto.new_id(),
        label=label,
        center=center,
        date_preference=preference.value,
        preferred_date=preferred_date if preference is DatePreference.CHOSEN_DATE else None,
        status=RequestStatus.DRAFT.value,
        idempotency_key=idempotency_key.strip(),
    )
    session.add(request)
    _build_applicants(session, request.id, applicants)
    session.flush()
    audit.record(
        session,
        actor=principal,
        action="request.create",
        object_type="booking_request",
        object_id=request.id,
        correlation_id=correlation_id,
        details={"applicants": len(applicants), "center": center},
    )
    return request, True


def list_requests(
    session: Session, *, status: str | None = None, batch_id: str | None = None
) -> list[BookingRequest]:
    statement = select(BookingRequest)
    if status:
        statement = statement.where(BookingRequest.status == parse_status(status).value)
    if batch_id:
        statement = statement.where(BookingRequest.batch_id == batch_id)
    statement = statement.order_by(BookingRequest.created_at, BookingRequest.id)
    return list(session.scalars(statement))


def load_request(session: Session, request_id: str) -> BookingRequest:
    request = session.get(BookingRequest, request_id)
    if request is None:
        raise not_found("Request")
    return request


def update_request(
    session: Session,
    principal: Principal,
    request: BookingRequest,
    changes: dict,
    *,
    correlation_id: str | None = None,
) -> BookingRequest:
    unknown = set(changes) - set(UPDATE_FIELDS)
    if unknown:
        raise invalid(f"Unsupported request field(s): {', '.join(sorted(unknown))}.", "UNKNOWN_FIELD")
    if "center" in changes:
        center = (changes["center"] or "").strip()
        if not center:
            raise invalid("A center/city is required.", "MISSING_CENTER")
        request.center = center
    for field in ("label",):
        if field in changes:
            setattr(request, field, changes[field])
    if "date_preference" in changes or "preferred_date" in changes:
        preference_value = changes.get("date_preference", request.date_preference)
        preferred = changes.get("preferred_date", request.preferred_date)
        preference = _date_preference(preference_value, preferred)
        request.date_preference = preference.value
        request.preferred_date = preferred if preference is DatePreference.CHOSEN_DATE else None
    session.flush()
    audit.record(
        session,
        actor=principal,
        action="request.update",
        object_type="booking_request",
        object_id=request.id,
        correlation_id=correlation_id,
        details={"fields": sorted(changes)},
    )
    return request


def transition_request(
    session: Session,
    principal: Principal,
    request: BookingRequest,
    target: str,
    *,
    reason: str | None = None,
    correlation_id: str | None = None,
) -> BookingRequest:
    target_status = parse_status(target)
    current_status = RequestStatus(request.status)
    assert_transition(current_status, target_status)
    request.status = target_status.value
    if reason:
        request.status_reason = reason.strip()[:300]
    session.flush()
    if target_status.value in STOP_WORK_STATES:
        cancel_open_tasks(
            session,
            principal,
            request.id,
            reason=f"request_{target_status.value}",
            correlation_id=correlation_id,
        )
    audit.record(
        session,
        actor=principal,
        action="request.transition",
        object_type="booking_request",
        object_id=request.id,
        correlation_id=correlation_id,
        details={"from": current_status.value, "to": target_status.value},
    )
    return request


def add_applicant(
    session: Session,
    principal: Principal,
    request: BookingRequest,
    *,
    person_id: str,
    role: str | None = None,
    correlation_id: str | None = None,
) -> Applicant:
    get_person(session, person_id, allow_archived=False)
    if any(applicant.person_id == person_id for applicant in request.applicants):
        raise conflict("That person is already on this request.", "DUPLICATE_APPLICANT")
    if len(request.applicants) >= MAX_APPLICANTS:
        raise invalid(
            f"A booking request cannot contain more than {MAX_APPLICANTS} applicants.",
            "INVALID_APPLICANT_COUNT",
        )
    next_position = max((applicant.position for applicant in request.applicants), default=0) + 1
    applicant = Applicant(
        id=crypto.new_id(),
        request_id=request.id,
        person_id=person_id,
        position=next_position,
        role=role,
    )
    session.add(applicant)
    session.flush()
    audit.record(
        session,
        actor=principal,
        action="request.applicant.add",
        object_type="booking_request",
        object_id=request.id,
        correlation_id=correlation_id,
        details={"position": next_position},
    )
    return applicant


def remove_applicant(
    session: Session,
    principal: Principal,
    request: BookingRequest,
    person_id: str,
    *,
    correlation_id: str | None = None,
) -> None:
    if len(request.applicants) <= 1:
        raise invalid(
            "A booking request must keep at least one applicant.",
            "INVALID_APPLICANT_COUNT",
        )
    target = next((a for a in request.applicants if a.person_id == person_id), None)
    if target is None:
        raise not_found("Applicant")
    session.delete(target)
    session.flush()
    audit.record(
        session,
        actor=principal,
        action="request.applicant.remove",
        object_type="booking_request",
        object_id=request.id,
        correlation_id=correlation_id,
    )


def duplicate_request(
    session: Session,
    data_key: bytes,
    principal: Principal,
    request: BookingRequest,
    *,
    label: str | None = None,
    correlation_id: str | None = None,
) -> BookingRequest:
    copy = BookingRequest(
        id=crypto.new_id(),
        batch_id=request.batch_id,
        label=label or f"{request.label or 'Request'} (copy)",
        center=request.center,
        date_preference=request.date_preference,
        preferred_date=request.preferred_date,
        status=RequestStatus.DRAFT.value,
    )
    session.add(copy)
    for applicant in request.applicants:
        session.add(
            Applicant(
                id=crypto.new_id(),
                request_id=copy.id,
                person_id=applicant.person_id,
                position=applicant.position,
                role=applicant.role,
            )
        )
    session.flush()
    audit.record(
        session,
        actor=principal,
        action="request.duplicate",
        object_type="booking_request",
        object_id=copy.id,
        correlation_id=correlation_id,
        details={"source_request_id": request.id},
    )
    return copy


def delete_request(
    session: Session,
    principal: Principal,
    request: BookingRequest,
    *,
    correlation_id: str | None = None,
) -> None:
    """Permanently delete a request and all its data.

    Only requests in terminal states (cancelled, completed, failed, needs_manual)
    can be deleted. This is a privacy-compliant way to remove data under the
    retention policy.
    """
    if request.status not in STOP_WORK_STATES:
        raise invalid("Only cancelled or completed requests can be deleted.", "REQUEST_NOT_TERMINATED")
    request_id = request.id
    session.delete(request)
    session.flush()
    audit.record(
        session,
        actor=principal,
        action="request.delete",
        object_type="booking_request",
        object_id=request_id,
        correlation_id=correlation_id,
    )


def serialize(request: BookingRequest, data_key: bytes) -> dict:
    return serialize_request(request, data_key)
