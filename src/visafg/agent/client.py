"""HTTP client for the Central Backend (T5.1–T5.3).

The agent only ever calls outbound over HTTPS (or loopback HTTP for local tests).
It never accepts inbound connections and never contacts the provider itself.
"""
from __future__ import annotations

from urllib.parse import urlsplit

import httpx

from visafg.agent.identity import AgentIdentity
from visafg.common.config import ConfigError

_LOOPBACK = frozenset({"127.0.0.1", "::1", "localhost"})


class AgentClientError(Exception):
    def __init__(self, status_code: int, code: str) -> None:
        super().__init__(f"Backend rejected the request ({status_code} {code}).")
        self.status_code = status_code
        self.code = code


def validate_backend_url(url: str) -> str:
    parsed = urlsplit(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ConfigError("Backend URL must be an absolute http(s) URL.")
    if parsed.scheme == "http" and parsed.hostname not in _LOOPBACK:
        raise ConfigError("The agent refuses plain HTTP to a non-loopback backend; use HTTPS.")
    return url.rstrip("/")


class AgentClient:
    def __init__(
        self,
        base_url: str,
        token: str | None = None,
        *,
        http: httpx.Client | None = None,
        timeout: float = 15.0,
    ) -> None:
        self.base_url = validate_backend_url(base_url)
        self.token = token
        self._http = http or httpx.Client(base_url=self.base_url, timeout=timeout)

    def enroll(
        self, code: str, name: str, capabilities: dict | None = None
    ) -> AgentIdentity:
        response = self._post(
            "/api/v1/agents/enroll",
            {"code": code, "name": name, "capabilities": capabilities or {}},
            authenticated=False,
        )
        body = response.json()
        self.token = body["token"]
        return AgentIdentity(
            backend_url=self.base_url, agent_id=body["agent"]["id"], token=self.token
        )

    def heartbeat(self, state: str = "running", capabilities: dict | None = None) -> dict:
        payload: dict = {"state": state}
        if capabilities is not None:
            payload["capabilities"] = capabilities
        return self._post("/api/v1/agents/heartbeat", payload).json()

    def lease(self, lease_seconds: int = 60) -> dict | None:
        body = self._post("/api/v1/tasks/lease", {"lease_seconds": lease_seconds}).json()
        return body.get("task")

    def renew(self, task_id: str, lease_seconds: int = 60) -> dict:
        return self._post(
            f"/api/v1/tasks/{task_id}/lease", {"lease_seconds": lease_seconds}
        ).json()

    def release(self, task_id: str, outcome: str, error_code: str | None = None) -> dict:
        return self._post(
            f"/api/v1/tasks/{task_id}/release",
            {"outcome": outcome, "error_code": error_code},
        ).json()

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> AgentClient:
        return self

    def __exit__(self, *_exc) -> None:
        self.close()

    def _post(self, path: str, payload: dict, *, authenticated: bool = True) -> httpx.Response:
        headers = {}
        if authenticated:
            if not self.token:
                raise AgentClientError(401, "AUTH_REQUIRED")
            headers["Authorization"] = f"Bearer {self.token}"
        response = self._http.post(path, json=payload, headers=headers)
        if response.status_code >= 400:
            raise AgentClientError(response.status_code, _error_code(response))
        return response


def _error_code(response: httpx.Response) -> str:
    try:
        return str(response.json()["error"]["code"])
    except (ValueError, KeyError, TypeError):
        return f"HTTP_{response.status_code}"
