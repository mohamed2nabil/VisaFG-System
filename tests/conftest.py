"""Shared test fixtures. Synthetic data only: no real person, phone, passport, SMS, or secret."""
from __future__ import annotations

import base64
import logging
import os

import pytest

TEST_DATA_KEY = base64.b64encode(b"0" * 32).decode()  # test-only key for synthetic data

os.environ.setdefault("VISAFG_DATA_KEY", TEST_DATA_KEY)


@pytest.fixture(autouse=True)
def _capture_logs(caplog):
    caplog.set_level(logging.DEBUG)
    return caplog


def logs_text(caplog) -> str:
    """Every formatted log line emitted during a test."""
    from visafg.common.logging import JsonFormatter

    return "\n".join(JsonFormatter().format(record) for record in caplog.records)
