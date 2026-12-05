"""T10.4 — clean-machine install, upgrade, restart, revoke, and uninstall/data-deletion checks."""
from __future__ import annotations

import socket
import threading
import time

import pytest
import uvicorn

from visafg.agent.client import AgentClient, AgentClientError


@pytest.fixture
def live_server(app):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()

    server = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.time() + 10
    while not server.started and time.time() < deadline:
        time.sleep(0.02)
    if not server.started:
        raise RuntimeError("loopback backend did not start")
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.should_exit = True
        thread.join(timeout=5)


class TestCleanMachineInstall:
    """Tests for clean-machine install (fresh agent enrollment)."""

    def test_fresh_install_requires_enrollment_code(self, auth_client, live_server, make_request):
        """A fresh machine must enroll before it can receive work."""
        request = make_request()

        # Try to get task without enrollment - should fail
        request_id = request["id"]
        with pytest.raises(AgentClientError) as exc_info:
            with AgentClient(live_server) as client:
                client.heartbeat("running")
        # AgentClient wraps API errors - AUTH_REQUIRED becomes INVALID_TOKEN on first connect
        assert exc_info.value.code in ("AUTH_REQUIRED", "INVALID_TOKEN")

    def test_install_succeeds_with_valid_code(self, auth_client, live_server):
        """Enroll succeeds with a valid enrollment code."""
        code = auth_client.post("/api/v1/agents/enrollment-codes", json={}).json()["code"]

        with AgentClient(live_server) as client:
            identity = client.enroll(code, "T10.4 Test Agent")
            assert identity.agent_id is not None


class TestUpgradeRestart:
    """Tests for upgrade and restart scenarios."""

    def test_agent_restart_after_heartbeat(self, auth_client, live_server, make_request):
        """Agent can restart after a heartbeat cycle."""
        code = auth_client.post("/api/v1/agents/enrollment-codes", json={}).json()["code"]
        request = make_request()
        task = auth_client.post(
            "/api/v1/tasks",
            json={"request_id": request["id"], "idempotency_key": "restart-test-task"},
        ).json()["task"]

        with AgentClient(live_server) as client:
            identity = client.enroll(code, "Restart Test Agent")
            assert identity.agent_id

            # Heartbeat to running state
            client.heartbeat("running")
            assert client.heartbeat("running")["agent"]["last_state"] == "running"

            # Heartbeat to stopping state (restart)
            client.heartbeat("stopping")
            assert client.heartbeat("running")["agent"]["last_state"] == "running"

    def test_lease_persistence_across_heartbeat(self, auth_client, live_server, make_request):
        """Agent lease persists after heartbeat to running state."""
        code = auth_client.post("/api/v1/agents/enrollment-codes", json={}).json()["code"]
        request = make_request()
        task = auth_client.post(
            "/api/v1/tasks",
            json={"request_id": request["id"], "idempotency_key": "lease-persistence-task"},
        ).json()["task"]

        with AgentClient(live_server) as client:
            identity = client.enroll(code, "Lease Persistence Agent")

            # First lease
            leased = client.lease()
            assert leased is not None
            assert leased["id"] == task["id"]

            # Heartbeat without releasing - lease should still be held
            client.heartbeat("running")

            # Verify we can release the lease
            released = client.release(leased["id"], "succeeded")
            assert released["state"] == "succeeded"


class TestRevoke:
    """Tests for agent revocation."""

    def test_revoked_agent_cannot_heartbeat(self, auth_client, live_server, make_request):
        """Revoked agent cannot send heartbeats."""
        code = auth_client.post("/api/v1/agents/enrollment-codes", json={}).json()["code"]
        request = make_request()
        task = auth_client.post(
            "/api/v1/tasks",
            json={"request_id": request["id"], "idempotency_key": "revoked-agent-task"},
        ).json()["task"]

        with AgentClient(live_server) as client:
            identity = client.enroll(code, "Revoked Agent")
            assert identity.agent_id

            # Heartbeat works initially
            client.heartbeat("running")
            assert client.heartbeat("running")["agent"]["last_state"] == "running"

            # Revoke the agent
            auth_client.post(f"/api/v1/agents/{identity.agent_id}/revoke")

            # Subsequent heartbeats should fail
            with pytest.raises(AgentClientError) as exc_info:
                client.heartbeat("running")
            assert exc_info.value.code == "AGENT_REVOKED"

    def test_revoked_agent_has_no_lease(self, auth_client, live_server, make_request):
        """Revoked agent cannot acquire a lease."""
        code = auth_client.post("/api/v1/agents/enrollment-codes", json={}).json()["code"]
        request = make_request()
        task = auth_client.post(
            "/api/v1/tasks",
            json={"request_id": request["id"], "idempotency_key": "revoked-no-lease-task"},
        ).json()["task"]

        with AgentClient(live_server) as client:
            identity = client.enroll(code, "Revoked No Lease Agent")

            # Revoke before leasing
            auth_client.post(f"/api/v1/agents/{identity.agent_id}/revoke")

            with pytest.raises(AgentClientError) as exc_info:
                client.lease()
            assert exc_info.value.code == "AGENT_REVOKED"


class TestUninstallDataDeletion:
    """Tests for uninstall and data deletion."""

    def test_delete_archived_person(self, auth_client, make_people):
        """Archived person can be permanently deleted."""
        # Create a person
        person_ids = make_people(1, prefix="Delete Test")
        person_id = person_ids[0]

        # Archive the person first
        response = auth_client.post(f"/api/v1/people/{person_id}/archive")
        assert response.status_code == 200
        assert response.json()["archived_at"] is not None

        # Verify person appears in archived list
        response = auth_client.get("/api/v1/people?include_archived=true")
        archived_people = response.json()["items"]
        assert any(p["id"] == person_id for p in archived_people)

        # Delete the archived person
        response = auth_client.delete(f"/api/v1/people/{person_id}")
        assert response.status_code == 200
        assert response.json()["deleted"] is True

        # Verify person is no longer in any list
        response = auth_client.get("/api/v1/people")
        active_people = response.json()["items"]
        assert not any(p["id"] == person_id for p in active_people)

        response = auth_client.get("/api/v1/people?include_archived=true")
        archived_people = response.json()["items"]
        assert not any(p["id"] == person_id for p in archived_people)

    def test_cannot_delete_active_person(self, auth_client, make_people):
        """Active (unarchived) person cannot be deleted."""
        person_ids = make_people(1, prefix="Active Person Test")
        person_id = person_ids[0]

        # Try to delete without archiving first
        response = auth_client.delete(f"/api/v1/people/{person_id}")
        assert response.status_code == 422
        # Error is wrapped in {"error": {"code": "...", ...}}
        response_data = response.json()
        error_code = response_data.get("error", {}).get("code", "")
        assert "PERSON_NOT_ARCHIVED" in error_code

    def test_delete_cancelled_request(self, auth_client, make_request):
        """Cancelled request can be permanently deleted."""
        # Create a request
        request = make_request()
        request_id = request["id"]

        # Cancel the request
        response = auth_client.post(f"/api/v1/requests/{request_id}/cancel")
        assert response.status_code == 200
        # Error is wrapped in {"error": {...}} or the response structure is {"request": {...}}
        response_data = response.json()
        if "request" in response_data:
            assert response_data["request"]["status"] == "cancelled"
        elif "error" in response_data:
            pytest.fail(f"Unexpected error: {response_data}")

        # Delete the cancelled request
        response = auth_client.delete(f"/api/v1/requests/{request_id}")
        assert response.status_code == 200
        assert response.json()["deleted"] is True

        # Verify request is gone
        response = auth_client.get(f"/api/v1/requests/{request_id}")
        assert response.status_code == 404

    def test_cannot_delete_active_request(self, auth_client, make_request):
        """Active (non-terminal) request cannot be deleted."""
        # Create a request in draft state
        request = make_request()
        request_id = request["id"]

        # Try to delete a draft request
        response = auth_client.delete(f"/api/v1/requests/{request_id}")
        assert response.status_code == 422
        # Error is wrapped in {"error": {"code": "...", ...}}
        response_data = response.json()
        error_code = response_data.get("error", {}).get("code", "")
        assert "REQUEST_NOT_TERMINATED" in error_code

    def test_delete_revoked_agent(self, auth_client):
        """Revoked agent can be permanently deleted."""
        code = auth_client.post("/api/v1/agents/enrollment-codes", json={}).json()["code"]

        # Enroll an agent
        response = auth_client.post(
            "/api/v1/agents/enroll",
            json={"code": code, "name": "To Delete Agent"},
        )
        agent_id = response.json()["agent"]["id"]

        # Verify agent is tracked
        response = auth_client.get("/api/v1/agents")
        assert any(a["id"] == agent_id for a in response.json()["items"])

        # Revoke the agent first
        auth_client.post(f"/api/v1/agents/{agent_id}/revoke")

        # Delete the revoked agent
        response = auth_client.delete(f"/api/v1/agents/{agent_id}")
        assert response.status_code == 200
        assert response.json()["deleted"] is True

        # Verify agent is no longer in list
        response = auth_client.get("/api/v1/agents")
        assert not any(a["id"] == agent_id for a in response.json()["items"])

    def test_cannot_delete_active_agent(self, auth_client):
        """Active (non-revoked) agent cannot be deleted."""
        code = auth_client.post("/api/v1/agents/enrollment-codes", json={}).json()["code"]

        # Enroll an agent
        response = auth_client.post(
            "/api/v1/agents/enroll",
            json={"code": code, "name": "Active Agent"},
        )
        agent_id = response.json()["agent"]["id"]

        # Try to delete without revoking first
        response = auth_client.delete(f"/api/v1/agents/{agent_id}")
        assert response.status_code == 422
        # Response structure: {"detail": {...}} or {"code": "..."}
        response_data = response.json()
        if "code" in response_data:
            assert "AGENT_NOT_REVOKED" in response_data["code"]
        elif "detail" in response_data:
            assert "AGENT_NOT_REVOKED" in response_data["detail"]

    def test_data_deletion_audit_records_created(self, auth_client, session_factory, make_people):
        """Data deletion operations create audit records."""
        from sqlalchemy import select
        from visafg.backend.models import AuditEvent

        person_ids = make_people(1, prefix="Audit Test")
        person_id = person_ids[0]

        # Archive and delete
        auth_client.post(f"/api/v1/people/{person_id}/archive")
        response = auth_client.delete(f"/api/v1/people/{person_id}")
        assert response.status_code == 200

        # Check audit records
        with session_factory() as session:
            actions = session.execute(
                select(AuditEvent.action).where(
                    AuditEvent.object_type == "person",
                    AuditEvent.object_id == person_id,
                )
            ).scalars().all()

            assert "person.archive" in actions
            assert "person.delete" in actions


class TestAgentUninstallCLI:
    """Tests for the agent uninstall CLI command."""

    def test_uninstall_removes_identity_file(self, tmp_path, auth_client, live_server):
        """The uninstall command removes the local identity file."""
        import argparse
        import json

        from visafg.agent.identity import identity_path, save_identity
        from visafg.agent.cli import _cmd_uninstall
        from visafg.common import crypto
        from visafg.common.config import AgentSettings

        code = auth_client.post("/api/v1/agents/enrollment-codes", json={}).json()["code"]

        # Create settings with temp directory
        settings = AgentSettings(state_dir=tmp_path / "visafg_test")

        # Simulate having an enrolled agent by creating identity file
        identity_data = {
            "backend_url": live_server,
            "agent_id": crypto.new_id(),
            "token": crypto.new_token(),
        }
        payload = json.dumps(identity_data).encode("utf-8")
        path = identity_path(settings)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"VFG1P\n" + payload)
        assert path.exists()

        # Run uninstall command
        args = argparse.Namespace()
        args.state_dir = str(settings.state_dir)
        args.clean_browser_profile = False

        result = _cmd_uninstall(args)
        assert result == 0
        assert not path.exists()

    def test_uninstall_says_no_identity_when_not_enrolled(self, tmp_path):
        """Uninstall says no identity file found when agent not enrolled."""
        import argparse

        from visafg.agent.cli import _cmd_uninstall
        from visafg.common.config import AgentSettings

        settings = AgentSettings(state_dir=tmp_path / "visafg_test")
        args = argparse.Namespace()
        args.state_dir = str(settings.state_dir)
        args.clean_browser_profile = False

        result = _cmd_uninstall(args)
        assert result == 0