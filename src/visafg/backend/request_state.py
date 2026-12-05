"""Validated booking-request state machine (D-034, spec §9).

Every transition is explicit and auditable. Terminal states cannot run work again.
"""
from __future__ import annotations

from visafg.backend.models import RequestStatus
from visafg.common.errors import conflict, invalid

S = RequestStatus

TERMINAL = frozenset({S.COMPLETED, S.CANCELLED})
# Active states that may be paused, cancelled, or marked completed by the owner.
ACTIVE = frozenset(
    {
        S.READY,
        S.MONITORING,
        S.QUEUED,
        S.RUNNING,
        S.WAITING_MANUAL,
        S.NEEDS_MANUAL,
        S.PAUSED,
    }
)

TRANSITIONS: dict[RequestStatus, frozenset[RequestStatus]] = {
    S.DRAFT: frozenset({S.READY, S.CANCELLED}),
    S.READY: frozenset({S.QUEUED, S.MONITORING, S.PAUSED, S.CANCELLED, S.FAILED}),
    S.QUEUED: frozenset({S.RUNNING, S.WAITING_MANUAL, S.NEEDS_MANUAL, S.PAUSED, S.CANCELLED, S.FAILED}),
    S.RUNNING: frozenset(
        {S.MONITORING, S.WAITING_MANUAL, S.NEEDS_MANUAL, S.PAUSED, S.COMPLETED, S.FAILED}
    ),
    S.MONITORING: frozenset(
        {S.RUNNING, S.WAITING_MANUAL, S.NEEDS_MANUAL, S.PAUSED, S.COMPLETED, S.FAILED}
    ),
    S.WAITING_MANUAL: frozenset(
        {S.READY, S.MONITORING, S.PAUSED, S.CANCELLED, S.COMPLETED, S.FAILED}
    ),
    S.NEEDS_MANUAL: frozenset({S.READY, S.PAUSED, S.CANCELLED, S.COMPLETED, S.FAILED}),
    S.PAUSED: frozenset({S.READY, S.QUEUED, S.CANCELLED}),
    S.FAILED: frozenset({S.READY, S.CANCELLED}),
    S.COMPLETED: frozenset(),
    S.CANCELLED: frozenset(),
}


def _validate_target(target: str) -> RequestStatus:
    try:
        return RequestStatus(target)
    except ValueError:
        raise invalid(f"Unknown request status '{target}'.", "UNKNOWN_STATUS") from None


def can_transition(current: RequestStatus, target: RequestStatus) -> bool:
    if current in TERMINAL:
        return False
    if target is S.COMPLETED:
        # D-034: the owner may finish any active request; draft work is not active yet.
        return current in ACTIVE
    if target is S.CANCELLED:
        # Cancelling an unfinished draft or failed request is explicit and terminal;
        # any active request may also be abandoned by its owner.
        return current in ACTIVE or target in TRANSITIONS.get(current, frozenset())
    return target in TRANSITIONS.get(current, frozenset())


def assert_transition(current: RequestStatus, target: RequestStatus) -> RequestStatus:
    if can_transition(current, target):
        return target
    raise conflict(
        f"Cannot move a request from '{current.value}' to '{target.value}'.",
        "INVALID_STATE_TRANSITION",
    )


def parse_status(value: str) -> RequestStatus:
    return _validate_target(value)
