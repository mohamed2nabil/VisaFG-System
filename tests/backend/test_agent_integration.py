"""T5.1–T5.3 acceptance — a real agent client against a real loopback server."""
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


def test_enroll_heartbeat_lease_release_and_revoke(auth_client, live_server, make_request):
    code = auth_client.post("/api/v1/agents/enrollment-codes", json={}).json()["code"]
    request = make_request("live-integration-request")
    task = auth_client.post(
        "/api/v1/tasks",
        json={"request_id": request["id"], "idempotency_key": "live-integration-task"},
    ).json()["task"]

    with AgentClient(live_server) as client:
        identity = client.enroll(code, "Live Integration Agent")
        assert identity.agent_id

        heartbeat = client.heartbeat("running", {"browser": "chromium"})
        assert heartbeat["agent"]["last_state"] == "running"
        assert heartbeat["agent"]["capabilities"] == {"browser": "chromium"}

        leased = client.lease()
        assert leased is not None
        assert leased["id"] == task["id"]
        assert client.lease() is None  # no duplicate lease

        released = client.release(leased["id"], "succeeded")
        assert released["state"] == "succeeded"

        auth_client.post(f"/api/v1/agents/{identity.agent_id}/revoke")
        with pytest.raises(AgentClientError) as caught:
            client.heartbeat("running")
        assert caught.value.code == "AGENT_REVOKED"
