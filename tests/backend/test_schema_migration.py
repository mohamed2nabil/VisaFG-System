"""T4.2 — the initial migration creates the full Phase 4 schema."""
from __future__ import annotations

from alembic.config import Config
from sqlalchemy import create_engine, inspect

from alembic import command
from visafg.common.config import REPO_ROOT

EXPECTED_TABLES = {
    "operator",
    "owner_session",
    "person",
    "request_batch",
    "request_batch_member",
    "booking_request",
    "applicant",
    "audit_event",
    "agent",
    "enrollment_code",
    "task",
    "availability_sighting",
    "notification",
}


def test_alembic_upgrade_creates_schema(tmp_path, monkeypatch):
    monkeypatch.delenv("VISAFG_DATABASE_URL", raising=False)
    database_path = tmp_path / "migrated.db"
    config = Config(str(REPO_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(REPO_ROOT / "alembic"))
    config.set_main_option("sqlalchemy.url", f"sqlite:///{database_path}")

    command.upgrade(config, "head")

    engine = create_engine(f"sqlite:///{database_path}")
    try:
        tables = set(inspect(engine).get_table_names())
    finally:
        engine.dispose()
    assert EXPECTED_TABLES <= tables


def test_migration_is_reversible(tmp_path, monkeypatch):
    monkeypatch.delenv("VISAFG_DATABASE_URL", raising=False)
    database_path = tmp_path / "reversible.db"
    config = Config(str(REPO_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(REPO_ROOT / "alembic"))
    config.set_main_option("sqlalchemy.url", f"sqlite:///{database_path}")

    command.upgrade(config, "head")
    command.downgrade(config, "base")

    engine = create_engine(f"sqlite:///{database_path}")
    try:
        assert set(inspect(engine).get_table_names()) == {"alembic_version"}
    finally:
        engine.dispose()
