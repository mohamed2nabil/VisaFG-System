"""T9.1 — dashboard overview and per-request status views."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from visafg.backend.api.app import create_app
from visafg.backend.models import Notification, Task
from visafg.common import crypto


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_overview_requires_owner(anonymous_client):
    response = anonymous_client.get("/api/v1/dashboard/overview")
    assert response.status_code == 401

    request_response = anonymous_client.get("/api/v1/dashboard/requests/does-not-exist")
    assert request_response.status_code == 401


def test_agent_token_cannot_open_dashboard(
    auth_client, anonymous_client, make_request, enroll_agent
):
    make_request("dashboard-agent-request")
    _, token = enroll_agent("Dashboard Agent")

    overview = anonymous_client.get("/api/v1/dashboard/overview", headers=_auth(token))
    assert overview.status_code == 401

    request = make_request("dashboard-agent-request-2")
    detail = anonymous_client.get(
        f"/api/v1/dashboard/requests/{request['id']}", headers=_auth(token)
    )
    assert detail.status_code == 401


def test_overview_empty_state(auth_client):
    response = auth_client.get("/api/v1/dashboard/overview")
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["requests"]["count"] == 0
    assert body["requests"]["by_status"] == {}
    assert body["tasks"]["open_count"] == 0
    assert body["agents"]["count"] == 0
    assert body["devices"]["count"] == 0
    assert "phase 6" in body["devices"]["note"].lower()
    assert body["notifications"]["unread_count"] == 0
    assert body["notifications"]["recent"] == []
    assert "generated_at" in body


def test_overview_shows_request_task_and_agent_status(
    auth_client, make_request, enroll_agent, session_factory
):
    request = make_request("dashboard-full-request")
    task_response = auth_client.post(
        "/api/v1/tasks",
        json={"request_id": request["id"], "kind": "prepare", "idempotency_key": "dash-task"},
    )
    assert task_response.status_code == 201
    agent, token = enroll_agent("Dashboard Full Agent")
    heartbeat = auth_client.post(
        "/api/v1/agents/heartbeat", headers=_auth(token), json={"state": "running"}
    )
    assert heartbeat.status_code == 200, heartbeat.text

    with session_factory() as session:
        notification = Notification(
            id=crypto.new_id(),
            kind="manual_action",
            request_id=request["id"],
            dedupe_key="dash-notify-1",
            message=f"Request {request['id'][:8]} needs manual action: TEST_CODE at Synthetic Center.",
        )
        session.add(notification)
        session.commit()

    response = auth_client.get("/api/v1/dashboard/overview")
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["requests"]["count"] == 1
    item = body["requests"]["items"][0]
    assert item["id"] == request["id"]
    assert item["short_id"] == request["id"][:8]
    assert item["status"] in ("draft", "ready", "monitoring", "queued", "running", "paused")
    assert item["next_action"] is not None or item["status"] in ("completed", "cancelled")

    assert body["tasks"]["open_count"] == 1
    assert body["tasks"]["open"][0]["id"] == task_response.json()["task"]["id"]
    assert body["tasks"]["counts_by_state"].get("queued", 0) >= 1

    assert body["agents"]["count"] == 1
    agent_view = body["agents"]["items"][0]
    assert agent_view["id"] == agent["id"]
    assert agent_view["last_state"] == "running"
    assert agent_view["online"] is True
    assert "token" not in response.text
    assert token not in response.text

    assert body["notifications"]["unread_count"] == 1
    assert body["notifications"]["recent"][0]["message"].startswith(
        f"Request {request['id'][:8]}"
    )


def test_request_status_view(auth_client, make_request, session_factory):
    request = make_request("dashboard-detail-request")

    with session_factory() as session:
        task = Task(id=crypto.new_id(), request_id=request["id"], kind="prepare", state="queued")
        notification = Notification(
            id=crypto.new_id(),
            kind="manual_action",
            request_id=request["id"],
            dedupe_key="dash-detail-1",
            message="Detail notification.",
        )
        session.add_all([task, notification])
        session.commit()

    response = auth_client.get(f"/api/v1/dashboard/requests/{request['id']}")
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["request"]["id"] == request["id"]
    assert body["request"]["applicant_count"] == 1
    assert body["tasks"][0]["kind"] == "prepare"
    assert body["tasks"][0]["state"] == "queued"
    assert body["notifications"][0]["message"] == "Detail notification."
    assert body["next_action"] is not None
    assert "passport_number" not in response.text
    assert "token" not in response.text


def test_request_status_missing_request_is_404(auth_client):
    response = auth_client.get("/api/v1/dashboard/requests/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404


def test_root_serves_dashboard_when_dist_missing(settings, session_factory, tmp_path):
    narrowed = replace(settings, dashboard_dist=tmp_path / "does-not-exist")
    app = create_app(narrowed, session_factory)
    with TestClient(app) as client:
        response = client.get("/")
    assert response.status_code == 200
    body = response.json()
    assert body["dashboard"] == "not built"
    assert "npm run build" in body["hint"]


def test_root_serves_built_dashboard(settings, session_factory, tmp_path: Path):
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<!doctype html><title>VisaFG Dashboard</title>")
    app = create_app(replace(settings, dashboard_dist=dist), session_factory)
    with TestClient(app) as client:
        response = client.get("/")
    assert response.status_code == 200
    assert "VisaFG Dashboard" in response.text
