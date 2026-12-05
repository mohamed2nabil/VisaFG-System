"""People registry routes (FR-001–FR-003)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from visafg.backend.api.deps import correlation_id, get_db, get_settings, require_owner
from visafg.backend.api.schemas import PersonIn, PersonPatch
from visafg.backend.auth import Principal
from visafg.backend.services import people as people_service
from visafg.backend.services.common import serialize_person
from visafg.common.config import Settings

router = APIRouter(prefix="/api/v1/people", tags=["people"])


@router.post("", status_code=201)
def create_person(
    payload: PersonIn,
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    principal: Principal = Depends(require_owner),
    cid: str | None = Depends(correlation_id),
) -> dict:
    person = people_service.create_person(
        session,
        settings.data_key,
        principal,
        full_name=payload.full_name,
        relationship=payload.relationship,
        date_of_birth=payload.date_of_birth,
        nationality=payload.nationality,
        passport_number=payload.passport_number,
        passport_expiry=payload.passport_expiry,
        notes=payload.notes,
        correlation_id=cid,
    )
    return serialize_person(person, settings.data_key)


@router.get("")
def list_people(
    search: str | None = Query(default=None),
    include_archived: bool = Query(default=False),
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    principal: Principal = Depends(require_owner),
) -> dict:
    people = people_service.list_people(session, search=search, include_archived=include_archived)
    return {
        "items": [serialize_person(person, settings.data_key) for person in people],
        "count": len(people),
    }


@router.get("/{person_id}")
def get_person(
    person_id: str,
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    principal: Principal = Depends(require_owner),
) -> dict:
    person = people_service.load_person(session, person_id)
    return serialize_person(person, settings.data_key)


@router.patch("/{person_id}")
def update_person(
    person_id: str,
    payload: PersonPatch,
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    principal: Principal = Depends(require_owner),
    cid: str | None = Depends(correlation_id),
) -> dict:
    person = people_service.load_person(session, person_id)
    changes = payload.model_dump(exclude_unset=True)
    people_service.update_person(
        session, settings.data_key, principal, person, changes, correlation_id=cid
    )
    return serialize_person(person, settings.data_key)


@router.post("/{person_id}/archive")
def archive_person(
    person_id: str,
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    principal: Principal = Depends(require_owner),
    cid: str | None = Depends(correlation_id),
) -> dict:
    person = people_service.load_person(session, person_id)
    people_service.archive_person(session, principal, person, correlation_id=cid)
    return serialize_person(person, settings.data_key)


@router.delete("/{person_id}")
def delete_person(
    person_id: str,
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    principal: Principal = Depends(require_owner),
    cid: str | None = Depends(correlation_id),
) -> dict:
    """Permanently delete an archived person and all her data (FR-002)."""
    person = people_service.load_person(session, person_id)
    people_service.delete_person(session, principal, person, correlation_id=cid)
    return {"deleted": True, "person_id": person_id}
