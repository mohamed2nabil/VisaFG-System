"""T5.2–T5.3 — heartbeat loop and safe shutdown."""
from __future__ import annotations

import threading

import pytest

from visafg.agent.provider.base import (
    FieldAmbiguous,
    ProviderChallenge,
    ProviderUnavailable,
)
from visafg.agent.runner import run_agent
from visafg.common.config import AgentSettings


class FakeClient:
    def __init__(self, tasks=None):
        self._tasks = list(tasks or [])
        self.heartbeats: list[str] = []
        self.released: list[tuple] = []
        self.closed = False

    def heartbeat(self, state="running", capabilities=None):
        self.heartbeats.append(state)
        return {"status": "ok"}

    def lease(self, lease_seconds=60):
        return self._tasks.pop(0) if self._tasks else None

    def release(self, task_id, outcome, error_code=None):
        self.released.append((task_id, outcome, error_code))
        return {}

    def close(self):
        self.closed = True


def _settings(tmp_path) -> AgentSettings:
    return AgentSettings(state_dir=tmp_path, poll_interval_seconds=0.01, heartbeat_seconds=0.01)


def test_safe_shutdown_always_sends_stopping(tmp_path):
    stop = threading.Event()
    stop.set()
    client = FakeClient()
    run_agent(_settings(tmp_path), client, stop_event=stop)
    assert client.heartbeats[0] == "running"
    assert client.heartbeats[-1] == "stopping"
    assert client.closed is True


def test_successful_task_is_released(tmp_path):
    stop = threading.Event()

    def handler(_task):
        stop.set()
        return "succeeded"

    client = FakeClient([{"id": "task-1"}])
    run_agent(_settings(tmp_path), client, handler=handler, stop_event=stop)
    assert client.released == [("task-1", "succeeded", None)]
    assert "stopping" in client.heartbeats
    assert client.closed is True


def test_handler_failure_is_retryable_and_redacted(tmp_path):
    stop = threading.Event()

    def handler(_task):
        stop.set()
        raise RuntimeError("synthetic failure with A1234567")

    client = FakeClient([{"id": "task-2"}])
    run_agent(_settings(tmp_path), client, handler=handler, stop_event=stop)
    assert client.released == [("task-2", "failed_retryable", "HANDLER_ERROR")]


@pytest.mark.parametrize(
    ("error", "outcome", "code"),
    [
        (ProviderChallenge("synthetic challenge"), "waiting_manual", "PROVIDER_CHALLENGE"),
        (FieldAmbiguous("synthetic ambiguity"), "waiting_manual", "FIELD_AMBIGUOUS"),
        (ProviderUnavailable("synthetic outage"), "failed_retryable", "PROVIDER_UNAVAILABLE"),
    ],
)
def test_provider_stops_map_to_safe_outcomes(tmp_path, error, outcome, code):
    stop = threading.Event()

    def handler(_task):
        stop.set()
        raise error

    client = FakeClient([{"id": "task-3"}])
    run_agent(_settings(tmp_path), client, handler=handler, stop_event=stop)
    assert client.released == [("task-3", outcome, code)]


def test_handler_can_request_manual_handoff(tmp_path):
    stop = threading.Event()

    def handler(_task):
        stop.set()
        return "waiting_manual"

    client = FakeClient([{"id": "task-4"}])
    run_agent(_settings(tmp_path), client, handler=handler, stop_event=stop)
    assert client.released == [("task-4", "waiting_manual", None)]
