"""T5.1–T5.2 — enrollment, heartbeat, capabilities, and revocation."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from visafg.backend.models import Agent, EnrollmentCode
from visafg.common import crypto


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_enrollment_code_is_stored_hashed(auth_client, session_factory):
    response = auth_client.post("/api/v1/agents/enrollment-codes", json={})
    assert response.status_code == 201
    code = response.json()["code"]
    with session_factory() as session:
        row = session.scalar(select(EnrollmentCode))
        assert row is not None
        assert row.code_hash == crypto.token_hash(code)
        assert row.code_hash != code


def test_enrollment_code_is_single_use(auth_client):
    code = auth_client.post("/api/v1/agents/enrollment-codes", json={}).json()["code"]
    first = auth_client.post(
        "/api/v1/agents/enroll", json={"code": code, "name": "First Agent"}
    )
    second = auth_client.post(
        "/api/v1/agents/enroll", json={"code": code, "name": "Second Agent"}
    )
    assert first.status_code == 201
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "ENROLLMENT_CODE_USED"


def test_expired_enrollment_code_is_rejected(auth_client, session_factory):
    code = auth_client.post("/api/v1/agents/enrollment-codes", json={}).json()["code"]
    with session_factory() as session:
        row = session.scalar(select(EnrollmentCode))
        row.expires_at = datetime.now(UTC) - timedelta(minutes=1)
        session.commit()
    response = auth_client.post(
        "/api/v1/agents/enroll", json={"code": code, "name": "Late Agent"}
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "ENROLLMENT_CODE_EXPIRED"


def test_enrollment_code_creation_requires_owner(client):
    response = client.post("/api/v1/agents/enrollment-codes", json={})
    assert response.status_code == 401


def test_heartbeat_requires_agent_token(client):
    response = client.post("/api/v1/agents/heartbeat", json={"state": "running"})
    assert response.status_code == 401


def test_heartbeat_updates_state_and_capabilities(auth_client, enroll_agent, session_factory):
    agent, token = enroll_agent("Heartbeat Agent")
    response = auth_client.post(
        "/api/v1/agents/heartbeat",
        headers=_auth(token),
        json={"state": "running", "capabilities": {"browser": "chromium"}},
    )
    assert response.status_code == 200
    body = response.json()["agent"]
    assert body["last_state"] == "running"
    assert body["capabilities"] == {"browser": "chromium"}
    assert body["last_heartbeat_at"] is not None

    with session_factory() as session:
        row = session.get(Agent, agent["id"])
        assert row.last_state == "running"
        assert row.capabilities["browser"] == "chromium"


def test_revoked_agent_is_rejected_on_next_call(auth_client, enroll_agent):
    agent, token = enroll_agent("Revoked Agent")
    assert auth_client.post(f"/api/v1/agents/{agent['id']}/revoke").status_code == 200
    response = auth_client.post(
        "/api/v1/agents/heartbeat", headers=_auth(token), json={"state": "running"}
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "AGENT_REVOKED"


def test_agent_listing_never_exposes_tokens(auth_client, enroll_agent):
    agent, token = enroll_agent("Listed Agent")
    response = auth_client.get("/api/v1/agents")
    assert response.status_code == 200
    assert token not in response.text
    item = response.json()["items"][0]
    assert item["id"] == agent["id"]
    assert "token" not in item


def test_enrollment_audit_does_not_contain_the_code(auth_client, session_factory):
    code = auth_client.post("/api/v1/agents/enrollment-codes", json={}).json()["code"]
    auth_client.post("/api/v1/agents/enroll", json={"code": code, "name": "Audited Agent"})
    response = auth_client.get("/api/v1/audit-events", params={"object_type": "agent"})
    assert response.status_code == 200
    assert code not in response.text
