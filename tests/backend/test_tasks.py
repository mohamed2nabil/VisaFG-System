"""T5.3 — atomic leasing, renewal, release, and stale-lease recovery."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from visafg.backend.models import Task


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _create_task(auth_client, request_id: str, key: str = "task-1") -> dict:
    response = auth_client.post(
        "/api/v1/tasks",
        json={"request_id": request_id, "kind": "prepare", "idempotency_key": key},
    )
    assert response.status_code == 201, response.text
    return response.json()["task"]


def _lease(auth_client, token: str, seconds: int = 60) -> dict | None:
    response = auth_client.post(
        "/api/v1/tasks/lease", headers=_auth(token), json={"lease_seconds": seconds}
    )
    assert response.status_code == 200, response.text
    return response.json()["task"]


def test_agent_leases_one_task_at_a_time(auth_client, make_request, enroll_agent):
    request = make_request("lease-request")
    task = _create_task(auth_client, request["id"])
    _, token = enroll_agent("Lease Agent")

    first = _lease(auth_client, token)
    assert first is not None
    assert first["id"] == task["id"]
    assert first["state"] == "leased"
    assert first["attempt"] == 1
    assert _lease(auth_client, token) is None


def test_release_succeeded_clears_lease(auth_client, make_request, enroll_agent):
    request = make_request("release-request")
    _create_task(auth_client, request["id"])
    _, token = enroll_agent("Release Agent")
    task = _lease(auth_client, token)

    response = auth_client.post(
        f"/api/v1/tasks/{task['id']}/release",
        headers=_auth(token),
        json={"outcome": "succeeded"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["state"] == "succeeded"
    assert body["agent_id"] is None
    assert body["lease_expires_at"] is None
    assert _lease(auth_client, token) is None


def test_released_task_returns_to_the_queue(auth_client, make_request, enroll_agent):
    request = make_request("requeue-request")
    _create_task(auth_client, request["id"])
    _, token = enroll_agent("Requeue Agent")
    task = _lease(auth_client, token)
    auth_client.post(
        f"/api/v1/tasks/{task['id']}/release", headers=_auth(token), json={"outcome": "released"}
    )
    again = _lease(auth_client, token)
    assert again is not None
    assert again["id"] == task["id"]
    assert again["attempt"] == 2


def test_second_agent_waits_for_expired_lease(
    auth_client, make_request, enroll_agent, session_factory
):
    request = make_request("expiry-request")
    task = _create_task(auth_client, request["id"])
    _, first_token = enroll_agent("First Agent")
    _, second_token = enroll_agent("Second Agent")

    assert _lease(auth_client, first_token)["id"] == task["id"]
    assert _lease(auth_client, second_token) is None

    with session_factory() as session:
        row = session.scalar(select(Task).where(Task.id == task["id"]))
        row.lease_expires_at = datetime.now(UTC) - timedelta(minutes=1)
        session.commit()

    recovered = _lease(auth_client, second_token)
    assert recovered is not None
    assert recovered["id"] == task["id"]
    assert recovered["attempt"] == 2
    assert recovered["state"] == "leased"


def test_only_the_lease_holder_can_renew_or_release(auth_client, make_request, enroll_agent):
    request = make_request("owner-check-request")
    _create_task(auth_client, request["id"])
    _, first_token = enroll_agent("Holder Agent")
    _, second_token = enroll_agent("Outsider Agent")
    task = _lease(auth_client, first_token)

    renew = auth_client.post(
        f"/api/v1/tasks/{task['id']}/lease", headers=_auth(second_token), json={}
    )
    assert renew.status_code == 409
    assert renew.json()["error"]["code"] == "LEASE_CONFLICT"

    release = auth_client.post(
        f"/api/v1/tasks/{task['id']}/release",
        headers=_auth(second_token),
        json={"outcome": "succeeded"},
    )
    assert release.status_code == 409

    renewed = auth_client.post(
        f"/api/v1/tasks/{task['id']}/lease", headers=_auth(first_token), json={"lease_seconds": 120}
    )
    assert renewed.status_code == 200
    assert renewed.json()["lease_expires_at"] is not None


def test_task_creation_is_idempotent(auth_client, make_request):
    request = make_request("idempotent-task-request")
    first = _create_task(auth_client, request["id"], key="same-task")
    second = auth_client.post(
        "/api/v1/tasks",
        json={"request_id": request["id"], "kind": "prepare", "idempotency_key": "same-task"},
    )
    assert second.status_code == 200
    assert second.json()["created"] is False
    assert second.json()["task"]["id"] == first["id"]


def test_task_requires_an_existing_request(auth_client):
    response = auth_client.post(
        "/api/v1/tasks", json={"request_id": "00000000-0000-0000-0000-000000000000"}
    )
    assert response.status_code == 404
