"""Read-only dashboard aggregation (T9.1).

Shows request, task, agent, device, and notification status plus a plain-language
next action per request (FR-030). No secrets, passport values, or raw applicant
identity data leave this module unmasked (FR-032).
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from visafg.backend.models import Agent, AvailabilitySighting, BookingRequest, Notification, Task
from visafg.backend.services.agents import serialize_agent
from visafg.backend.services.common import serialize_request
from visafg.backend.services.notifications import serialize_notification
from visafg.backend.services.requests import load_request
from visafg.backend.services.tasks import serialize_task
from visafg.common.config import Settings

OPEN_TASK_STATES = ("queued", "leased", "running", "waiting_manual", "failed_retryable")
RECENT_NOTIFICATIONS = 10
# D-026 heartbeat is 15 s; an agent with no heartbeat for four intervals is stale.
AGENT_STALE_SECONDS = 60

NEXT_ACTION: dict[str, str | None] = {
    "draft": "Complete the request: add 1-5 applicants and choose a center.",
    "ready": "Queue or start monitoring the request.",
    "queued": "Waiting for an agent assignment.",
    "running": "Work is in progress on the agent.",
    "monitoring": "Waiting for matching availability.",
    "waiting_manual": "Complete the manual handoff in the request's visible browser session.",
    "needs_manual": "Review the manual issue, then resume or cancel.",
    "paused": "Resume or cancel the request.",
    "failed": "Review the failure reason, then retry or cancel.",
    "completed": None,
    "cancelled": None,
}


def next_action(status: str) -> str | None:
    return NEXT_ACTION.get(status, "Review the request state.")


def _iso(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.isoformat()


def request_view(request_id: str, status: str, status_reason: str | None, label: str | None,
                 center: str, applicant_count: int, updated_at: datetime) -> dict:
    return {
        "id": request_id,
        "short_id": request_id[:8],
        "label": label,
        "center": center,
        "status": status,
        "status_reason": status_reason,
        "applicant_count": applicant_count,
        "next_action": next_action(status),
        "updated_at": _iso(updated_at),
    }


def agent_view(agent: Agent, now: datetime | None = None) -> dict:
    view = serialize_agent(agent)
    reference = now or datetime.now(UTC)
    last_seen = agent.last_heartbeat_at
    if last_seen is None:
        view["online"] = False
        return view
    if last_seen.tzinfo is None:
        last_seen = last_seen.replace(tzinfo=UTC)
    view["online"] = (
        agent.last_state == "running"
        and reference - last_seen <= timedelta(seconds=AGENT_STALE_SECONDS)
    )
    return view


def devices_view() -> dict:
    """Device enrollment is Phase 6; this build has no android device table."""
    return {
        "items": [],
        "count": 0,
        "note": "No Android device enrollment in this build (Phase 6 pending).",
    }


def overview(session: Session) -> dict:
    requests = list(session.scalars(select(BookingRequest).order_by(BookingRequest.created_at)))
    request_views = [
        request_view(
            r.id, r.status, r.status_reason, r.label, r.center,
            len(r.applicants), r.updated_at,
        )
        for r in requests
    ]
    statuses = [v["status"] for v in request_views]

    state_counts = dict(
        session.execute(
            select(Task.state, func.count()).group_by(Task.state)
        ).all()
    )
    open_tasks = list(
        session.scalars(select(Task).where(Task.state.in_(OPEN_TASK_STATES)))
    )
    open_tasks.sort(key=lambda t: (t.created_at, t.id))

    agents = list(session.scalars(select(Agent).order_by(Agent.created_at)))
    unread = session.scalar(
        select(func.count()).select_from(Notification).where(Notification.state == "unread")
    )
    recent = list(
        session.scalars(
            select(Notification)
            .order_by(Notification.created_at.desc(), Notification.id.desc())
            .limit(RECENT_NOTIFICATIONS)
        )
    )

    return {
        "requests": {
            "items": request_views,
            "count": len(request_views),
            "by_status": {s: statuses.count(s) for s in dict.fromkeys(statuses)},
        },
        "tasks": {
            "counts_by_state": {state: count for state, count in state_counts.items()},
            "open": [serialize_task(t) for t in open_tasks],
            "open_count": len(open_tasks),
        },
        "agents": {
            "items": [agent_view(a) for a in agents],
            "count": len(agents),
        },
        "devices": devices_view(),
        "notifications": {
            "unread_count": unread or 0,
            "recent": [serialize_notification(n) for n in recent],
        },
        "generated_at": datetime.now(UTC).isoformat(),
    }


def request_status(session: Session, settings: Settings, request_id: str) -> dict:
    request = load_request(session, request_id)
    tasks = [
        t
        for t in session.scalars(
            select(Task).where(Task.request_id == request.id).order_by(Task.created_at, Task.id)
        )
    ]
    notifications = list(
        reversed(
            list(
                session.scalars(
                    select(Notification)
                    .where(Notification.request_id == request.id)
                    .order_by(Notification.created_at.desc(), Notification.id.desc())
                    .limit(20)
                )
            )
        )
    )
    sightings = list(
        session.scalars(
            select(AvailabilitySighting)
            .where(AvailabilitySighting.request_id == request.id)
            .order_by(AvailabilitySighting.observed_at.desc())
            .limit(5)
        )
    )
    return {
        "request": serialize_request(request, settings.data_key),
        "next_action": next_action(request.status),
        "tasks": [serialize_task(t) for t in tasks],
        "notifications": [serialize_notification(n) for n in notifications],
        "latest_sightings": [
            {
                "id": s.id,
                "center": s.center,
                "day": s.day.isoformat(),
                "at": s.at,
                "kind": s.kind,
                "observed_at": s.observed_at.isoformat(),
            }
            for s in sightings
        ],
    }
