"""Shared service helpers: applicant limits, lookups, and safe serialization."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from visafg.backend.models import Applicant, BookingRequest, Person
from visafg.common import crypto
from visafg.common.errors import invalid, not_found
from visafg.common.redaction import mask_passport

MAX_APPLICANTS = 5
MIN_APPLICANTS = 1


def validate_group_size(size: int) -> int:
    if size < MIN_APPLICANTS or size > MAX_APPLICANTS:
        raise invalid(
            f"Group size must be between {MIN_APPLICANTS} and {MAX_APPLICANTS}.",
            "INVALID_GROUP_SIZE",
        )
    return size


def validate_applicant_count(count: int) -> int:
    if count < MIN_APPLICANTS or count > MAX_APPLICANTS:
        raise invalid(
            f"A booking request must contain between {MIN_APPLICANTS} and {MAX_APPLICANTS} applicants.",
            "INVALID_APPLICANT_COUNT",
        )
    return count


def ensure_unique_person_ids(person_ids: list[str]) -> list[str]:
    if len(set(person_ids)) != len(person_ids):
        raise invalid("The same person appears more than once.", "DUPLICATE_PERSON")
    return person_ids


def get_person(session: Session, person_id: str, *, allow_archived: bool = True) -> Person:
    person = session.get(Person, person_id)
    if person is None:
        raise not_found("Person")
    if person.archived_at is not None and not allow_archived:
        raise invalid("That person is archived and cannot be added to a request.", "PERSON_ARCHIVED")
    return person


def fetch_people(session: Session, person_ids: list[str]) -> list[Person]:
    ensure_unique_person_ids(person_ids)
    people = list(session.scalars(select(Person).where(Person.id.in_(person_ids))))
    by_id = {person.id: person for person in people}
    missing = [person_id for person_id in person_ids if person_id not in by_id]
    if missing:
        raise invalid(f"Unknown person id(s): {', '.join(missing)}.", "UNKNOWN_PERSON")
    for person in people:
        if person.archived_at is not None:
            raise invalid(f"Person '{person.full_name}' is archived.", "PERSON_ARCHIVED")
    return [by_id[person_id] for person_id in person_ids]


def passport_masked(person: Person, data_key: bytes) -> str | None:
    if not person.passport_number_enc:
        return None
    aad = f"person:{person.id}:passport_number"
    try:
        return mask_passport(crypto.decrypt_field(data_key, person.passport_number_enc, aad))
    except Exception:
        return "[REDACTED]"


def serialize_person(person: Person, data_key: bytes) -> dict:
    return {
        "id": person.id,
        "full_name": person.full_name,
        "relationship": person.relationship,
        "date_of_birth": _iso(person.date_of_birth),
        "nationality": person.nationality,
        "passport_masked": passport_masked(person, data_key),
        "passport_expiry": _iso(person.passport_expiry),
        "notes": person.notes,
        "archived_at": _iso(person.archived_at),
        "created_at": _iso(person.created_at),
        "updated_at": _iso(person.updated_at),
    }


def serialize_applicant(applicant: Applicant, data_key: bytes) -> dict:
    return {
        "id": applicant.id,
        "person": serialize_person(applicant.person, data_key),
        "position": applicant.position,
        "role": applicant.role,
    }


def serialize_request(request: BookingRequest, data_key: bytes) -> dict:
    return {
        "id": request.id,
        "batch_id": request.batch_id,
        "label": request.label,
        "center": request.center,
        "date_preference": request.date_preference,
        "preferred_date": _iso(request.preferred_date),
        "status": request.status,
        "status_reason": request.status_reason,
        "applicant_count": len(request.applicants),
        "applicants": [serialize_applicant(a, data_key) for a in request.applicants],
        "created_at": _iso(request.created_at),
        "updated_at": _iso(request.updated_at),
    }


def _iso(value) -> str | None:
    if value is None:
        return None
    return value.isoformat()
