"""Agent loop: heartbeat, optional task leasing, and safe shutdown (T5.2–T5.3)."""
from __future__ import annotations

import signal
import threading
import time
from collections.abc import Callable

from visafg.agent.client import AgentClient
from visafg.agent.provider.base import ProviderError
from visafg.common.config import AgentSettings

TaskHandler = Callable[[dict], str]
_VALID_OUTCOMES = frozenset(
    {"succeeded", "failed_retryable", "failed_terminal", "released", "waiting_manual"}
)


def run_agent(
    settings: AgentSettings,
    client: AgentClient,
    handler: TaskHandler | None = None,
    stop_event: threading.Event | None = None,
) -> None:
    """Heartbeat until stopped; only lease work when a handler is supplied."""
    stop = stop_event or threading.Event()
    restore_signals = _install_stop_handlers(stop)
    try:
        client.heartbeat("running")
        last_heartbeat = time.monotonic()
        while not stop.is_set():
            if handler is not None:
                task = client.lease()
                if task is not None:
                    outcome, error_code = _execute(handler, task)
                    client.release(task["id"], outcome, error_code)
            if time.monotonic() - last_heartbeat >= settings.heartbeat_seconds:
                client.heartbeat("running")
                last_heartbeat = time.monotonic()
            stop.wait(min(settings.poll_interval_seconds, settings.heartbeat_seconds))
    finally:
        try:
            client.heartbeat("stopping")
        except Exception:
            pass  # A lost backend must not prevent a safe local shutdown.
        restore_signals()
        client.close()


def _execute(handler: TaskHandler, task: dict) -> tuple[str, str | None]:
    try:
        outcome = handler(task) or "succeeded"
    except ProviderError as exc:
        # Only the typed code leaves the agent; provider text may hold sensitive data.
        if exc.retryable:
            return "failed_retryable", exc.code
        return "waiting_manual", exc.code
    except Exception:
        return "failed_retryable", "HANDLER_ERROR"
    if outcome not in _VALID_OUTCOMES:
        return "failed_retryable", "INVALID_OUTCOME"
    return outcome, None


def _install_stop_handlers(stop: threading.Event) -> Callable[[], None]:
    if threading.current_thread() is not threading.main_thread():
        return lambda: None
    previous: dict[int, object] = {}

    def _stop(_signum, _frame) -> None:
        stop.set()

    for signum in (signal.SIGINT, signal.SIGTERM):
        try:
            previous[signum] = signal.getsignal(signum)
            signal.signal(signum, _stop)
        except (ValueError, OSError):
            continue

    def restore() -> None:
        for signum, handler in previous.items():
            try:
                signal.signal(signum, handler)
            except (ValueError, OSError):
                pass

    return restore
