"""T5.1–T5.3 — agent HTTP client behavior (no live backend)."""
from __future__ import annotations

import httpx
import pytest

from visafg.agent.client import AgentClient, AgentClientError, validate_backend_url
from visafg.common.config import ConfigError


def _client(handler, token: str | None = "synthetic-token") -> AgentClient:
    http = httpx.Client(base_url="https://backend.test", transport=httpx.MockTransport(handler))
    return AgentClient("https://backend.test", token, http=http)


def test_backend_url_requires_https_except_loopback():
    assert validate_backend_url("https://backend.example/") == "https://backend.example"
    assert validate_backend_url("http://127.0.0.1:8000") == "http://127.0.0.1:8000"
    assert validate_backend_url("http://localhost:8000") == "http://localhost:8000"
    with pytest.raises(ConfigError):
        validate_backend_url("http://backend.example")
    with pytest.raises(ConfigError):
        validate_backend_url("ftp://backend.example")


def test_lease_sends_bearer_token_and_parses_task():
    seen: dict = {}

    def handler(request):
        seen["path"] = request.url.path
        seen["auth"] = request.headers.get("authorization")
        return httpx.Response(200, json={"task": {"id": "task-1", "state": "leased"}})

    client = _client(handler)
    task = client.lease()
    assert task == {"id": "task-1", "state": "leased"}
    assert seen["path"] == "/api/v1/tasks/lease"
    assert seen["auth"] == "Bearer synthetic-token"
    client.close()


def test_enroll_stores_the_issued_token():
    def handler(request):
        assert request.url.path == "/api/v1/agents/enroll"
        return httpx.Response(201, json={"agent": {"id": "agent-1"}, "token": "issued-token"})

    client = _client(handler, token=None)
    identity = client.enroll("enroll-code", "Agent Name")
    assert identity.agent_id == "agent-1"
    assert identity.token == "issued-token"
    assert client.token == "issued-token"
    client.close()


def test_backend_error_code_is_preserved():
    def handler(_request):
        return httpx.Response(403, json={"error": {"code": "AGENT_REVOKED"}})

    client = _client(handler)
    with pytest.raises(AgentClientError) as caught:
        client.heartbeat()
    assert caught.value.status_code == 403
    assert caught.value.code == "AGENT_REVOKED"
    client.close()


def test_authenticated_call_without_token_fails_locally():
    client = AgentClient("https://backend.test")
    with pytest.raises(AgentClientError) as caught:
        client.heartbeat()
    assert caught.value.code == "AUTH_REQUIRED"
    client.close()
