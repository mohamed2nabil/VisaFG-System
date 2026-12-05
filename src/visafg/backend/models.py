"""ORM models for the Phase 4 backend slice (T4.2).

The central `person` registry has no total-count cap. The five-applicant limit is
enforced per booking request in the service layer, never against the population.
"""
from __future__ import annotations

import enum
from datetime import UTC, date, datetime

from sqlalchemy import JSON, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.orm import relationship as orm_relationship

from visafg.backend.db import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


class RequestStatus(enum.StrEnum):
    DRAFT = "draft"
    READY = "ready"
    MONITORING = "monitoring"
    QUEUED = "queued"
    RUNNING = "running"
    WAITING_MANUAL = "waiting_manual"
    NEEDS_MANUAL = "needs_manual"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


class DatePreference(enum.StrEnum):
    ANY_AVAILABLE = "any_available"
    CHOSEN_DATE = "chosen_date"


class BatchStatus(enum.StrEnum):
    CREATED = "created"
    CANCELLED = "cancelled"


class Operator(Base):
    __tablename__ = "operator"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    username: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    display_name: Mapped[str | None] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class OwnerSession(Base):
    """Dashboard session; only the SHA-256 hash of the cookie token is stored (D-021)."""

    __tablename__ = "owner_session"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    operator_id: Mapped[str] = mapped_column(ForeignKey("operator.id", ondelete="CASCADE"), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Person(Base):
    __tablename__ = "person"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    relationship: Mapped[str | None] = mapped_column(String(80))
    date_of_birth: Mapped[date | None] = mapped_column(Date)
    nationality: Mapped[str | None] = mapped_column(String(80))
    passport_number_enc: Mapped[str | None] = mapped_column(Text)
    passport_expiry: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    applicants: Mapped[list[Applicant]] = orm_relationship(back_populates="person")


class RequestBatch(Base):
    """A grouping operation that produces one or more linked booking requests."""

    __tablename__ = "request_batch"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    label: Mapped[str | None] = mapped_column(String(200))
    group_size: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default=BatchStatus.CREATED.value, nullable=False)
    idempotency_key: Mapped[str | None] = mapped_column(String(120), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    members: Mapped[list[RequestBatchMember]] = orm_relationship(
        back_populates="batch", cascade="all, delete-orphan"
    )
    requests: Mapped[list[BookingRequest]] = orm_relationship(back_populates="batch")


class RequestBatchMember(Base):
    """Ordered source membership for a batch and the request it became."""

    __tablename__ = "request_batch_member"
    __table_args__ = (
        UniqueConstraint("batch_id", "person_id", name="uq_batch_member_person"),
        UniqueConstraint("batch_id", "position", name="uq_batch_member_position"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    batch_id: Mapped[str] = mapped_column(
        ForeignKey("request_batch.id", ondelete="CASCADE"), nullable=False, index=True
    )
    person_id: Mapped[str] = mapped_column(ForeignKey("person.id"), nullable=False, index=True)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    booking_request_id: Mapped[str | None] = mapped_column(ForeignKey("booking_request.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    batch: Mapped[RequestBatch] = orm_relationship(back_populates="members")
    person: Mapped[Person] = orm_relationship()


class BookingRequest(Base):
    __tablename__ = "booking_request"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    batch_id: Mapped[str | None] = mapped_column(
        ForeignKey("request_batch.id", ondelete="SET NULL"), index=True
    )
    label: Mapped[str | None] = mapped_column(String(200))
    center: Mapped[str] = mapped_column(String(120), nullable=False)
    date_preference: Mapped[str] = mapped_column(
        String(20), default=DatePreference.ANY_AVAILABLE.value, nullable=False
    )
    preferred_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(
        String(30), default=RequestStatus.DRAFT.value, nullable=False, index=True
    )
    status_reason: Mapped[str | None] = mapped_column(String(300))
    idempotency_key: Mapped[str | None] = mapped_column(String(120), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    batch: Mapped[RequestBatch | None] = orm_relationship(back_populates="requests")
    applicants: Mapped[list[Applicant]] = orm_relationship(
        back_populates="request", cascade="all, delete-orphan", order_by="Applicant.position"
    )


class Applicant(Base):
    """Request membership: a person linked to exactly one booking request."""

    __tablename__ = "applicant"
    __table_args__ = (
        UniqueConstraint("request_id", "person_id", name="uq_applicant_request_person"),
        UniqueConstraint("request_id", "position", name="uq_applicant_request_position"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    request_id: Mapped[str] = mapped_column(
        ForeignKey("booking_request.id", ondelete="CASCADE"), nullable=False, index=True
    )
    person_id: Mapped[str] = mapped_column(ForeignKey("person.id"), nullable=False, index=True)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    role: Mapped[str | None] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    request: Mapped[BookingRequest] = orm_relationship(back_populates="applicants")
    person: Mapped[Person] = orm_relationship(back_populates="applicants")


class AuditEvent(Base):
    __tablename__ = "audit_event"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    actor_type: Mapped[str] = mapped_column(String(20), nullable=False)
    actor_id: Mapped[str | None] = mapped_column(String(36))
    action: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    object_type: Mapped[str] = mapped_column(String(40), nullable=False)
    object_id: Mapped[str | None] = mapped_column(String(36), index=True)
    outcome: Mapped[str] = mapped_column(String(20), default="success", nullable=False)
    correlation_id: Mapped[str | None] = mapped_column(String(64))
    details: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class TaskState(enum.StrEnum):
    QUEUED = "queued"
    LEASED = "leased"
    RUNNING = "running"
    WAITING_MANUAL = "waiting_manual"
    SUCCEEDED = "succeeded"
    FAILED_RETRYABLE = "failed_retryable"
    FAILED_TERMINAL = "failed_terminal"
    CANCELLED = "cancelled"


class AgentStatus(enum.StrEnum):
    ACTIVE = "active"
    REVOKED = "revoked"


class Agent(Base):
    """An enrolled Windows installation (T5.1). Only the token hash is stored."""

    __tablename__ = "agent"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    status: Mapped[str] = mapped_column(
        String(20), default=AgentStatus.ACTIVE.value, nullable=False, index=True
    )
    capabilities: Mapped[dict | None] = mapped_column(JSON)
    last_state: Mapped[str | None] = mapped_column(String(20))
    last_heartbeat_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class EnrollmentCode(Base):
    """Single-use, expiring enrollment code for an agent or device (D-021)."""

    __tablename__ = "enrollment_code"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    code_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    purpose: Mapped[str] = mapped_column(String(20), default="agent", nullable=False)
    created_by: Mapped[str | None] = mapped_column(String(36))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    agent_id: Mapped[str | None] = mapped_column(ForeignKey("agent.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Task(Base):
    """Durable work item with an atomic lease (T5.3; extended in T7.1)."""

    __tablename__ = "task"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    request_id: Mapped[str] = mapped_column(
        ForeignKey("booking_request.id", ondelete="CASCADE"), nullable=False, index=True
    )
    agent_id: Mapped[str | None] = mapped_column(
        ForeignKey("agent.id", ondelete="SET NULL"), index=True
    )
    kind: Mapped[str] = mapped_column(String(40), default="prepare", nullable=False)
    state: Mapped[str] = mapped_column(
        String(30), default=TaskState.QUEUED.value, nullable=False, index=True
    )
    idempotency_key: Mapped[str | None] = mapped_column(String(120), unique=True, index=True)
    attempt: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_attempts: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    lease_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    next_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    payload: Mapped[dict | None] = mapped_column(JSON)
    last_error_code: Mapped[str | None] = mapped_column(String(60))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class AvailabilitySighting(Base):
    """Normalized availability observation matched to one request (FR-018, US-005)."""

    __tablename__ = "availability_sighting"
    __table_args__ = (
        UniqueConstraint("request_id", "slot_key", name="uq_sighting_request_slot"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    request_id: Mapped[str] = mapped_column(
        ForeignKey("booking_request.id", ondelete="CASCADE"), nullable=False, index=True
    )
    provider: Mapped[str] = mapped_column(String(60), nullable=False)
    center: Mapped[str] = mapped_column(String(120), nullable=False)
    slot_key: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    day: Mapped[date] = mapped_column(Date, nullable=False)
    at: Mapped[str] = mapped_column(String(5), nullable=False)
    kind: Mapped[str] = mapped_column(String(40), default="appointment", nullable=False)
    source: Mapped[str] = mapped_column(String(80), nullable=False)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Notification(Base):
    """Redacted in-dashboard notification (FR-031/FR-032, D-025)."""

    __tablename__ = "notification"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    kind: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    request_id: Mapped[str | None] = mapped_column(
        ForeignKey("booking_request.id", ondelete="CASCADE"), index=True
    )
    dedupe_key: Mapped[str] = mapped_column(String(200), unique=True, nullable=False, index=True)
    message: Mapped[str] = mapped_column(String(400), nullable=False)
    channel: Mapped[str] = mapped_column(String(20), default="in_app", nullable=False)
    state: Mapped[str] = mapped_column(String(20), default="unread", nullable=False, index=True)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


