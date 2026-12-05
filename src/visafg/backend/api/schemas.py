"""Request/response schemas. No schema ever exposes a raw passport number or token."""
from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class LoginIn(BaseModel):
    username: str
    password: str


class PersonIn(BaseModel):
    full_name: str
    relationship: str | None = None
    date_of_birth: date | None = None
    nationality: str | None = None
    passport_number: str | None = None
    passport_expiry: date | None = None
    notes: str | None = None


class PersonPatch(BaseModel):
    full_name: str | None = None
    relationship: str | None = None
    date_of_birth: date | None = None
    nationality: str | None = None
    passport_number: str | None = None
    passport_expiry: date | None = None
    notes: str | None = None


class ApplicantIn(BaseModel):
    person_id: str
    role: str | None = None


class RequestCreateIn(BaseModel):
    center: str
    idempotency_key: str
    date_preference: str = "any_available"
    preferred_date: date | None = None
    label: str | None = None
    applicants: list[ApplicantIn]


class RequestUpdateIn(BaseModel):
    label: str | None = None
    center: str | None = None
    date_preference: str | None = None
    preferred_date: date | None = None


class TransitionIn(BaseModel):
    to: str
    reason: str | None = None


class ApplicantAddIn(BaseModel):
    person_id: str
    role: str | None = None


class DuplicateIn(BaseModel):
    label: str | None = None


class BatchPreviewIn(BaseModel):
    person_ids: list[str] = Field(min_length=1)
    group_size: int = 5


class BatchCreateIn(BaseModel):
    person_ids: list[str] = Field(min_length=1)
    group_size: int = 5
    center: str
    idempotency_key: str
    date_preference: str = "any_available"
    preferred_date: date | None = None
    label: str | None = None


class EnrollmentCodeIn(BaseModel):
    expires_in_seconds: int = 900
    purpose: str = "agent"


class AgentEnrollIn(BaseModel):
    code: str
    name: str
    capabilities: dict | None = None


class HeartbeatIn(BaseModel):
    state: str = "running"
    capabilities: dict | None = None


class TaskCreateIn(BaseModel):
    request_id: str
    kind: str = "prepare"
    idempotency_key: str | None = None
    payload: dict | None = None


class LeaseIn(BaseModel):
    lease_seconds: int = 60


class ReleaseIn(BaseModel):
    outcome: str
    error_code: str | None = None


class TaskCancelIn(BaseModel):
    reason: str | None = None


class SlotIn(BaseModel):
    day: str
    at: str
    kind: str = "appointment"


class AvailabilityObservationIn(BaseModel):
    center: str
    provider: str = "mock"
    source: str | None = None
    slots: list[SlotIn] = Field(default_factory=list)
    stop_condition: str | None = None
    reason: str | None = None


class ErrorBody(BaseModel):
    code: str
    message: str
    details: object | None = None


class ErrorResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    error: ErrorBody
    correlation_id: str | None = None
