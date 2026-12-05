"""T7.1 — retry backoff, attempt limits, cancellation, and stop-work behavior."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from visafg.backend.models import Task
from visafg.backend.services.tasks import backoff_seconds


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _create_task(auth_client, request_id: str, key: str = "retry-task") -> dict:
    response = auth_client.post(
        "/api/v1/tasks",
        json={"request_id": request_id, "kind": "prepare", "idempotency_key": key},
    )
    assert response.status_code == 201, response.text
    return response.json()["task"]


def _lease(auth_client, token: str) -> dict | None:
    response = auth_client.post(
        "/api/v1/tasks/lease", headers=_auth(token), json={"lease_seconds": 60}
    )
    assert response.status_code == 200, response.text
    return response.json()["task"]


def _fail_retryable(auth_client, token: str, task_id: str, error_code: str = "PROVIDER_UNAVAILABLE"):
    return auth_client.post(
        f"/api/v1/tasks/{task_id}/release",
        headers=_auth(token),
        json={"outcome": "failed_retryable", "error_code": error_code},
    )


def _make_due(session_factory, task_id: str) -> None:
    with session_factory() as session:
        task = session.get(Task, task_id)
        task.next_attempt_at = datetime.now(UTC) - timedelta(seconds=1)
        session.commit()


def test_retryable_failure_schedules_backoff(auth_client, make_request, enroll_agent, session_factory):
    request = make_request("retry-request")
    task = _create_task(auth_client, request["id"])
    _, token = enroll_agent("Retry Agent")

    leased = _lease(auth_client, token)
    assert leased["attempt"] == 1
    failed = _fail_retryable(auth_client, token, task["id"])
    assert failed.status_code == 200
    body = failed.json()
    assert body["state"] == "failed_retryable"
    assert body["next_attempt_at"] is not None
    assert body["agent_id"] is None

    # The backoff window keeps the retry out of the queue until it is due.
    assert _lease(auth_client, token) is None

    _make_due(session_factory, task["id"])
    retried = _lease(auth_client, token)
    assert retried is not None
    assert retried["id"] == task["id"]
    assert retried["attempt"] == 2
    assert retried["state"] == "leased"


def test_retry_becomes_terminal_after_the_attempt_limit(
    auth_client, make_request, enroll_agent, session_factory
):
    request = make_request("exhausted-request")
    task = _create_task(auth_client, request["id"], key="exhausted-task")
    _, token = enroll_agent("Exhausted Agent")
    with session_factory() as session:
        row = session.get(Task, task["id"])
        row.max_attempts = 1
        session.commit()

    _lease(auth_client, token)
    failed = _fail_retryable(auth_client, token, task["id"])
    assert failed.status_code == 200
    assert failed.json()["state"] == "failed_terminal"
    assert failed.json()["next_attempt_at"] is None
    assert _lease(auth_client, token) is None


def test_backoff_is_capped_at_ten_minutes():
    assert backoff_seconds(1) == 30
    assert backoff_seconds(2) == 60
    assert backoff_seconds(3) == 120
    assert backoff_seconds(5) == 480
    assert backoff_seconds(9) == 600


def test_owner_cancellation_prevents_future_lease(auth_client, make_request, enroll_agent):
    request = make_request("cancel-task-request")
    task = _create_task(auth_client, request["id"], key="cancel-task")
    _, token = enroll_agent("Cancel Agent")

    response = auth_client.post(f"/api/v1/tasks/{task['id']}/cancel", json={"reason": "owner_stop"})
    assert response.status_code == 200
    assert response.json()["state"] == "cancelled"
    assert _lease(auth_client, token) is None


def test_cancelling_a_finished_task_is_rejected(auth_client, make_request, enroll_agent):
    request = make_request("finished-task-request")
    task = _create_task(auth_client, request["id"], key="finished-task")
    _, token = enroll_agent("Finished Agent")
    _lease(auth_client, token)
    auth_client.post(
        f"/api/v1/tasks/{task['id']}/release", headers=_auth(token), json={"outcome": "succeeded"}
    )

    response = auth_client.post(f"/api/v1/tasks/{task['id']}/cancel", json={})
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "TASK_TERMINAL"


def test_pausing_a_request_cancels_open_tasks(auth_client, make_request, session_factory):
    request = make_request("pause-work-request")
    task = _create_task(auth_client, request["id"], key="pause-work-task")
    auth_client.post(f"/api/v1/requests/{request['id']}/transition", json={"to": "ready"})

    paused = auth_client.post(f"/api/v1/requests/{request['id']}/pause")
    assert paused.status_code == 200

    with session_factory() as session:
        row = session.scalar(select(Task).where(Task.id == task["id"]))
        assert row.state == "cancelled"
        assert row.last_error_code == "request_paused"


def test_cancelling_a_request_cancels_open_tasks(auth_client, make_request, session_factory):
    request = make_request("cancel-work-request")
    task = _create_task(auth_client, request["id"], key="cancel-work-task")

    cancelled = auth_client.post(f"/api/v1/requests/{request['id']}/cancel")
    assert cancelled.status_code == 200

    with session_factory() as session:
        row = session.scalar(select(Task).where(Task.id == task["id"]))
        assert row.state == "cancelled"
        assert row.last_error_code == "request_cancelled"
