"""T8.3 — a filled form parks in waiting_manual before any final control is used."""
from __future__ import annotations

from sqlalchemy import select

from visafg.backend.models import Notification, Task


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _running_request(auth_client, request_id: str) -> None:
    for target in ("ready", "queued", "running"):
        response = auth_client.post(
            f"/api/v1/requests/{request_id}/transition", json={"to": target}
        )
        assert response.status_code == 200, response.text


def test_waiting_manual_parks_task_and_request(auth_client, make_request, enroll_agent, session_factory):
    request = make_request("handoff-request")
    _running_request(auth_client, request["id"])
    task = auth_client.post(
        "/api/v1/tasks",
        json={"request_id": request["id"], "idempotency_key": "handoff-task"},
    ).json()["task"]
    _, token = enroll_agent("Handoff Agent")

    leased = auth_client.post(
        "/api/v1/tasks/lease", headers=_auth(token), json={"lease_seconds": 60}
    ).json()["task"]
    released = auth_client.post(
        f"/api/v1/tasks/{leased['id']}/release",
        headers=_auth(token),
        json={"outcome": "waiting_manual"},
    )
    assert released.status_code == 200
    assert released.json()["state"] == "waiting_manual"
    assert released.json()["agent_id"] is None
    assert released.json()["lease_expires_at"] is None

    updated = auth_client.get(f"/api/v1/requests/{request['id']}").json()
    assert updated["status"] == "waiting_manual"
    assert updated["status_reason"] == "manual_handoff"

    notifications = auth_client.get(
        "/api/v1/notifications", params={"kind": "manual_action"}
    ).json()
    assert notifications["count"] == 1
    assert "MANUAL_HANDOFF" in notifications["items"][0]["message"]

    assert auth_client.post(
        "/api/v1/tasks/lease", headers=_auth(token), json={"lease_seconds": 60}
    ).json()["task"] is None

    with session_factory() as session:
        assert session.get(Task, task["id"]).state == "waiting_manual"
        assert session.scalar(select(Notification)).kind == "manual_action"


def test_handoff_cancels_other_open_work_but_not_the_parked_task(
    auth_client, make_request, enroll_agent
):
    request = make_request("handoff-siblings-request")
    _running_request(auth_client, request["id"])
    first = auth_client.post(
        "/api/v1/tasks",
        json={"request_id": request["id"], "idempotency_key": "handoff-first"},
    ).json()["task"]
    second = auth_client.post(
        "/api/v1/tasks",
        json={"request_id": request["id"], "idempotency_key": "handoff-second"},
    ).json()["task"]
    _, token = enroll_agent("Sibling Handoff Agent")

    leased = auth_client.post(
        "/api/v1/tasks/lease", headers=_auth(token), json={"lease_seconds": 60}
    ).json()["task"]
    assert leased["id"] == first["id"]
    auth_client.post(
        f"/api/v1/tasks/{leased['id']}/release",
        headers=_auth(token),
        json={"outcome": "waiting_manual"},
    )

    parked = auth_client.get(f"/api/v1/tasks/{first['id']}").json()
    cancelled = auth_client.get(f"/api/v1/tasks/{second['id']}").json()
    assert parked["state"] == "waiting_manual"
    assert cancelled["state"] == "cancelled"
    assert cancelled["last_error_code"] == "request_waiting_manual"
