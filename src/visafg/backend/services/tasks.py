"""Durable tasks with atomic leases and stale-lease recovery (T5.3)."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from visafg.backend import audit
from visafg.backend.auth import Principal
from visafg.backend.models import BookingRequest, Task, TaskState
from visafg.common import crypto
from visafg.common.errors import conflict, invalid, not_found

LEASE_STATES = (TaskState.LEASED.value, TaskState.RUNNING.value)
TERMINAL_STATES = (
    TaskState.SUCCEEDED.value,
    TaskState.FAILED_TERMINAL.value,
    TaskState.CANCELLED.value,
)
RETRYABLE_STATES = (TaskState.QUEUED.value, TaskState.FAILED_RETRYABLE.value)
DEFAULT_LEASE_SECONDS = 60
MAX_ATTEMPTS = 5
BACKOFF_BASE_SECONDS = 30
BACKOFF_CAP_SECONDS = 600
OUTCOMES = {
    "released": TaskState.QUEUED,
    "succeeded": TaskState.SUCCEEDED,
    "waiting_manual": TaskState.WAITING_MANUAL,
    "failed_retryable": TaskState.FAILED_RETRYABLE,
    "failed_terminal": TaskState.FAILED_TERMINAL,
}


def backoff_seconds(attempt: int) -> int:
    """D-026: 30 s × 2ⁿ capped at 10 min, where n is the completed attempt count."""
    exponent = max(attempt - 1, 0)
    return min(BACKOFF_BASE_SECONDS * (2**exponent), BACKOFF_CAP_SECONDS)



def _validate_lease_seconds(seconds: int) -> int:
    if seconds < 10 or seconds > 3600:
        raise invalid("Lease must be between 10 and 3600 seconds.", "INVALID_LEASE")
    return seconds


def expire_leases(session: Session, now: datetime | None = None) -> int:
    moment = now or datetime.now(UTC)
    result = session.execute(
        update(Task)
        .where(
            Task.state.in_(LEASE_STATES),
            Task.lease_expires_at.is_not(None),
            Task.lease_expires_at < moment,
        )
        .values(
            state=TaskState.QUEUED.value,
            agent_id=None,
            lease_expires_at=None,
            last_error_code="LEASE_EXPIRED",
            updated_at=moment,
        )
        .execution_options(synchronize_session=False)
    )
    return int(result.rowcount or 0)


def expire_retries(session: Session, now: datetime | None = None) -> int:
    """Fail tasks that have used every allowed attempt instead of retrying forever."""
    moment = now or datetime.now(UTC)
    result = session.execute(
        update(Task)
        .where(
            Task.state == TaskState.FAILED_RETRYABLE.value,
            Task.attempt >= Task.max_attempts,
        )
        .values(
            state=TaskState.FAILED_TERMINAL.value,
            next_attempt_at=None,
            updated_at=moment,
        )
        .execution_options(synchronize_session=False)
    )
    return int(result.rowcount or 0)


def create_task(
    session: Session,
    principal: Principal,
    *,
    request_id: str,
    kind: str = "prepare",
    idempotency_key: str | None = None,
    payload: dict | None = None,
    correlation_id: str | None = None,
) -> tuple[Task, bool]:
    request = session.get(BookingRequest, request_id)
    if request is None:
        raise not_found("Request")
    if idempotency_key:
        existing = session.scalar(select(Task).where(Task.idempotency_key == idempotency_key))
        if existing is not None:
            return existing, False
    task = Task(
        id=crypto.new_id(),
        request_id=request.id,
        kind=kind,
        state=TaskState.QUEUED.value,
        idempotency_key=idempotency_key,
        payload=payload,
    )
    session.add(task)
    session.flush()
    audit.record(
        session,
        actor=principal,
        action="task.create",
        object_type="task",
        object_id=task.id,
        correlation_id=correlation_id,
        details={"kind": kind, "request_id": request.id},
    )
    return task, True


def lease_task(
    session: Session,
    principal: Principal,
    *,
    lease_seconds: int = DEFAULT_LEASE_SECONDS,
) -> Task | None:
    _validate_lease_seconds(lease_seconds)
    now = datetime.now(UTC)
    expire_leases(session, now)
    expire_retries(session, now)
    claimable = (
        Task.state.in_(RETRYABLE_STATES),
        Task.attempt < Task.max_attempts,
        (Task.next_attempt_at.is_(None)) | (Task.next_attempt_at <= now),
    )
    candidate = session.scalar(
        select(Task)
        .where(*claimable)
        .order_by(Task.created_at, Task.id)
        .limit(1)
    )
    if candidate is None:
        session.flush()
        return None
    candidate_id = candidate.id
    deadline = now + timedelta(seconds=lease_seconds)
    claimed = session.execute(
        update(Task)
        .where(Task.id == candidate_id, *claimable)
        .values(
            state=TaskState.LEASED.value,
            agent_id=principal.id,
            lease_expires_at=deadline,
            next_attempt_at=None,
            attempt=Task.attempt + 1,
            updated_at=now,
        )
        .execution_options(synchronize_session=False)
    )
    if not claimed.rowcount:
        session.flush()
        return None
    session.expire_all()
    return session.get(Task, candidate_id)


def renew_lease(
    session: Session,
    principal: Principal,
    task_id: str,
    *,
    lease_seconds: int = DEFAULT_LEASE_SECONDS,
) -> Task:
    _validate_lease_seconds(lease_seconds)
    task = _owned_task(session, principal, task_id)
    if task.state not in LEASE_STATES:
        raise conflict("That task does not hold a lease.", "LEASE_CONFLICT")
    now = datetime.now(UTC)
    task.lease_expires_at = now + timedelta(seconds=lease_seconds)
    task.updated_at = now
    session.flush()
    return task


def release_task(
    session: Session,
    principal: Principal,
    task_id: str,
    *,
    outcome: str,
    error_code: str | None = None,
    correlation_id: str | None = None,
) -> Task:
    if outcome not in OUTCOMES:
        raise invalid(f"Unknown task outcome '{outcome}'.", "INVALID_TASK_OUTCOME")
    task = _owned_task(session, principal, task_id)
    if task.state not in LEASE_STATES:
        raise conflict("That task does not hold a lease.", "LEASE_CONFLICT")
    now = datetime.now(UTC)
    if outcome == "failed_retryable" and task.attempt >= task.max_attempts:
        task.state = TaskState.FAILED_TERMINAL.value
        task.next_attempt_at = None
        task.last_error_code = (error_code or "ATTEMPTS_EXHAUSTED")[:60]
    else:
        task.state = OUTCOMES[outcome].value
        if outcome == "failed_retryable":
            task.next_attempt_at = now + timedelta(seconds=backoff_seconds(task.attempt))
        else:
            task.next_attempt_at = None
        if error_code:
            task.last_error_code = error_code[:60]
    task.agent_id = None
    task.lease_expires_at = None
    task.updated_at = now
    session.flush()
    if outcome == "waiting_manual":
        _park_for_manual(
            session,
            principal,
            task,
            correlation_id=correlation_id,
        )
    audit.record(
        session,
        actor=principal,
        action="task.release",
        object_type="task",
        object_id=task.id,
        correlation_id=correlation_id,
        details={"outcome": outcome, "state": task.state},
    )
    return task


def _park_for_manual(
    session: Session,
    principal: Principal,
    task: Task,
    *,
    correlation_id: str | None,
) -> None:
    """A filled form stops before the final control and waits for the owner (D-010)."""
    from visafg.backend.models import RequestStatus
    from visafg.backend.request_state import can_transition
    from visafg.backend.services import notifications
    from visafg.backend.services.requests import transition_request

    request = session.get(BookingRequest, task.request_id)
    if request is None:
        return
    if can_transition(RequestStatus(request.status), RequestStatus.WAITING_MANUAL):
        transition_request(
            session,
            principal,
            request,
            RequestStatus.WAITING_MANUAL.value,
            reason="manual_handoff",
            correlation_id=correlation_id,
        )
    notifications.notify_manual_action(
        session,
        request,
        code="MANUAL_HANDOFF",
        actor=principal,
        correlation_id=correlation_id,
    )


def cancel_task(
    session: Session,
    principal: Principal,
    task: Task,
    *,
    reason: str | None = None,
    correlation_id: str | None = None,
) -> Task:
    if task.state == TaskState.CANCELLED.value:
        return task
    if task.state in TERMINAL_STATES:
        raise conflict("That task has already finished.", "TASK_TERMINAL")
    now = datetime.now(UTC)
    task.state = TaskState.CANCELLED.value
    task.agent_id = None
    task.lease_expires_at = None
    task.next_attempt_at = None
    task.last_error_code = (reason or "CANCELLED")[:60]
    task.updated_at = now
    session.flush()
    audit.record(
        session,
        actor=principal,
        action="task.cancel",
        object_type="task",
        object_id=task.id,
        correlation_id=correlation_id,
        details={"reason": reason or "cancelled", "request_id": task.request_id},
    )
    return task


def cancel_open_tasks(
    session: Session,
    principal: Principal,
    request_id: str,
    *,
    reason: str,
    correlation_id: str | None = None,
) -> int:
    """Stop assigned work when its request is paused, cancelled, completed, or failed."""
    open_tasks = list(
        session.scalars(
            select(Task).where(
                Task.request_id == request_id,
                Task.state.in_(RETRYABLE_STATES + LEASE_STATES),
            )
        )
    )
    for task in open_tasks:
        cancel_task(
            session,
            principal,
            task,
            reason=reason,
            correlation_id=correlation_id,
        )
    return len(open_tasks)


def _owned_task(session: Session, principal: Principal, task_id: str) -> Task:
    task = session.get(Task, task_id)
    if task is None:
        raise not_found("Task")
    if task.agent_id != principal.id:
        raise conflict("That task is leased by another agent.", "LEASE_CONFLICT")
    return task


def list_tasks(session: Session, *, state: str | None = None, request_id: str | None = None) -> list[Task]:
    statement = select(Task)
    if state:
        statement = statement.where(Task.state == state)
    if request_id:
        statement = statement.where(Task.request_id == request_id)
    statement = statement.order_by(Task.created_at, Task.id)
    return list(session.scalars(statement))


def load_task(session: Session, task_id: str) -> Task:
    task = session.get(Task, task_id)
    if task is None:
        raise not_found("Task")
    return task


def serialize_task(task: Task) -> dict:
    return {
        "id": task.id,
        "request_id": task.request_id,
        "agent_id": task.agent_id,
        "kind": task.kind,
        "state": task.state,
        "attempt": task.attempt,
        "max_attempts": task.max_attempts,
        "lease_expires_at": task.lease_expires_at.isoformat() if task.lease_expires_at else None,
        "next_attempt_at": task.next_attempt_at.isoformat() if task.next_attempt_at else None,
        "payload": task.payload,
        "last_error_code": task.last_error_code,
        "created_at": task.created_at.isoformat(),
        "updated_at": task.updated_at.isoformat(),
    }
