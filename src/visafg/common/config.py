"""Environment-backed settings. Secrets come from the environment and are never written to disk."""
from __future__ import annotations

import base64
import binascii
import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]


class ConfigError(Exception):
    """The environment is missing or inconsistent; the process must not start."""


def _data_key(env: Mapping[str, str]) -> bytes:
    raw = env.get("VISAFG_DATA_KEY", "")
    try:
        key = base64.b64decode(raw, validate=True)
    except (binascii.Error, ValueError):
        key = b""
    if len(key) != 32:
        raise ConfigError(
            "VISAFG_DATA_KEY must be base64 for exactly 32 bytes. "
            "Create one with `visafg-backend gen-key`; the backend does not start without it."
        )
    return key


@dataclass(frozen=True)
class Settings:
    database_url: str
    data_key: bytes
    session_ttl_seconds: int = 12 * 3600
    log_level: str = "INFO"
    dashboard_dist: Path = REPO_ROOT / "dashboard" / "dist"

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> Settings:
        env = os.environ if env is None else env
        return cls(
            database_url=env.get("VISAFG_DATABASE_URL", f"sqlite:///{REPO_ROOT / 'data' / 'visafg.db'}"),
            data_key=_data_key(env),
            session_ttl_seconds=int(env.get("VISAFG_SESSION_TTL_SECONDS", 12 * 3600)),
            log_level=env.get("VISAFG_LOG_LEVEL", "INFO").upper(),
        )


@dataclass(frozen=True)
class AgentSettings:
    """Windows Agent local configuration (backend URL lives in the config file, not the environment)."""

    state_dir: Path
    poll_interval_seconds: float = 5.0
    heartbeat_seconds: float = 15.0
    headless: bool = False
