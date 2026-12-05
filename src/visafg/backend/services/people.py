"""People registry: create, update, archive, list (FR-001–FR-003)."""
from __future__ import annotations

from datetime import UTC, date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from visafg.backend import audit
from visafg.backend.auth import Principal
from visafg.backend.models import Person
from visafg.backend.services.common import get_person
from visafg.common import crypto
from visafg.common.errors import invalid

FIELD_NAMES = (
    "full_name",
    "relationship",
    "date_of_birth",
    "nationality",
    "passport_number",
    "passport_expiry",
    "notes",
)


def _clean_name(full_name: str) -> str:
    name = full_name.strip()
    if not name:
        raise invalid("A person needs a name.", "INVALID_PERSON_NAME")
    return name


def create_person(
    session: Session,
    data_key: bytes,
    principal: Principal,
    *,
    full_name: str,
    relationship: str | None = None,
    date_of_birth: date | None = None,
    nationality: str | None = None,
    passport_number: str | None = None,
    passport_expiry: date | None = None,
    notes: str | None = None,
    correlation_id: str | None = None,
) -> Person:
    person = Person(
        id=crypto.new_id(),
        full_name=_clean_name(full_name),
        relationship=relationship,
        date_of_birth=date_of_birth,
        nationality=nationality,
        passport_expiry=passport_expiry,
        notes=notes,
    )
    if passport_number:
        person.passport_number_enc = crypto.encrypt_field(
            data_key, passport_number, f"person:{person.id}:passport_number"
        )
    session.add(person)
    session.flush()
    audit.record(
        session,
        actor=principal,
        action="person.create",
        object_type="person",
        object_id=person.id,
        correlation_id=correlation_id,
        details={"has_passport": bool(passport_number)},
    )
    return person


def update_person(
    session: Session,
    data_key: bytes,
    principal: Principal,
    person: Person,
    changes: dict,
    *,
    correlation_id: str | None = None,
) -> Person:
    unknown = set(changes) - set(FIELD_NAMES)
    if unknown:
        raise invalid(f"Unsupported person field(s): {', '.join(sorted(unknown))}.", "UNKNOWN_FIELD")
    if "full_name" in changes:
        person.full_name = _clean_name(changes["full_name"])
    for field in ("relationship", "date_of_birth", "nationality", "passport_expiry", "notes"):
        if field in changes:
            setattr(person, field, changes[field])
    if "passport_number" in changes:
        value = changes["passport_number"]
        person.passport_number_enc = (
            crypto.encrypt_field(data_key, value, f"person:{person.id}:passport_number")
            if value
            else None
        )
    session.flush()
    audit.record(
        session,
        actor=principal,
        action="person.update",
        object_type="person",
        object_id=person.id,
        correlation_id=correlation_id,
        details={"fields": sorted(changes)},
    )
    return person


def archive_person(
    session: Session,
    principal: Principal,
    person: Person,
    *,
    correlation_id: str | None = None,
) -> Person:
    if person.archived_at is None:
        person.archived_at = datetime.now(UTC)
        session.flush()
        audit.record(
            session,
            actor=principal,
            action="person.archive",
            object_type="person",
            object_id=person.id,
            correlation_id=correlation_id,
        )
    return person


def delete_person(
    session: Session,
    principal: Principal,
    person: Person,
    *,
    correlation_id: str | None = None,
) -> None:
    """Permanently delete an archived person and all her data.

    Only archived persons can be deleted. This is a privacy-compliant way to
    remove personal data under the retention policy.
    """
    if person.archived_at is None:
        raise invalid("Only archived persons can be deleted.", "PERSON_NOT_ARCHIVED")
    person_id = person.id
    # Delete cascades to applicants automatically due to foreign key
    session.delete(person)
    session.flush()
    audit.record(
        session,
        actor=principal,
        action="person.delete",
        object_type="person",
        object_id=person_id,
        correlation_id=correlation_id,
    )


def list_people(
    session: Session, *, search: str | None = None, include_archived: bool = False
) -> list[Person]:
    statement = select(Person)
    if not include_archived:
        statement = statement.where(Person.archived_at.is_(None))
    if search:
        statement = statement.where(Person.full_name.ilike(f"%{search.strip()}%"))
    statement = statement.order_by(Person.full_name, Person.id)
    return list(session.scalars(statement))


def load_person(session: Session, person_id: str) -> Person:
    return get_person(session, person_id)
