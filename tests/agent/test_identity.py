"""T5.1 — protected local identity storage."""
from __future__ import annotations

import os

import pytest

from visafg.agent.identity import (
    AgentIdentity,
    identity_path,
    load_identity,
    save_identity,
)
from visafg.common.config import AgentSettings, ConfigError


def _settings(tmp_path) -> AgentSettings:
    return AgentSettings(state_dir=tmp_path / "state")


def test_identity_round_trip(tmp_path):
    settings = _settings(tmp_path)
    identity = AgentIdentity("https://backend.example", "agent-1", "synthetic-token")
    save_identity(settings, identity)
    assert load_identity(settings) == identity

    if os.name != "nt":
        assert (identity_path(settings).stat().st_mode & 0o777) == 0o600
        assert (settings.state_dir.stat().st_mode & 0o777) == 0o700


def test_missing_identity_is_a_config_error(tmp_path):
    with pytest.raises(ConfigError, match="not enrolled"):
        load_identity(_settings(tmp_path))


def test_damaged_identity_is_rejected(tmp_path):
    settings = _settings(tmp_path)
    settings.state_dir.mkdir(parents=True)
    identity_path(settings).write_bytes(b"not a visa fg identity")
    with pytest.raises(ConfigError, match="not recognized"):
        load_identity(settings)
