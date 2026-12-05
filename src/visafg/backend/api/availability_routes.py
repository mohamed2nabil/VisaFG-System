"""Availability observation ingestion and redacted history (T7.3)."""
from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from visafg.backend.api.deps import correlation_id, get_db, require_agent, require_owner
from visafg.backend.api.schemas import AvailabilityObservationIn
from visafg.backend.auth import Principal
from visafg.backend.services import availability as availability_service

router = APIRouter(prefix="/api/v1/availability", tags=["availability"])


@router.post("/observations")
def record_observation(
    payload: AvailabilityObservationIn,
    response: Response,
    session: Session = Depends(get_db),
    principal: Principal = Depends(require_agent),
    cid: str | None = Depends(correlation_id),
) -> dict:
    source = payload.source or f"agent:{principal.id}"
    created, matched = availability_service.record_observation(
        session,
        principal,
        provider=payload.provider,
        center=payload.center,
        slots=[slot.model_dump() for slot in payload.slots],
        source=source,
        correlation_id=cid,
    )
    stopped = []
    if payload.stop_condition:
        stopped = availability_service.apply_stop_condition(
            session,
            principal,
            center=payload.center,
            code=payload.stop_condition,
            reason=payload.reason,
            correlation_id=cid,
        )
    response.status_code = 201 if created else 200
    return {
        "created": len(created),
        "sightings": [availability_service.serialize_sighting(item) for item in created],
        "matched_requests": matched,
        "stopped_requests": [request.id for request in stopped],
    }


@router.get("")
def list_availability(
    request_id: str | None = Query(default=None),
    center: str | None = Query(default=None),
    day: date | None = Query(default=None),
    session: Session = Depends(get_db),
    principal: Principal = Depends(require_owner),
) -> dict:
    sightings = availability_service.list_sightings(
        session, request_id=request_id, center=center, day=day
    )
    return {
        "items": [availability_service.serialize_sighting(item) for item in sightings],
        "count": len(sightings),
    }
