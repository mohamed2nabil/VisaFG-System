"""T8.1 — request-scoped profile create/recover/destroy and cross-request protection."""
from __future__ import annotations

import json

import pytest

from visafg.agent.browser.profiles import (
    MARKER,
    InvalidRequestId,
    ProfileBusy,
    ProfileConflict,
    ProfileManager,
    ProfileNotFound,
)


def _manager(tmp_path) -> ProfileManager:
    return ProfileManager(tmp_path / "profiles")


def test_create_recover_and_destroy(tmp_path):
    manager = _manager(tmp_path)
    profile = manager.create("req-0001")
    assert profile.path.is_dir()
    marker = json.loads((profile.path / MARKER).read_text())
    assert marker["request_id"] == "req-0001"
    assert set(marker) == {"request_id", "created_at"}

    recovered = manager.recover("req-0001")
    assert recovered == profile
    assert manager.exists("req-0001")

    manager.destroy("req-0001")
    assert not profile.path.exists()
    with pytest.raises(ProfileNotFound):
        manager.recover("req-0001")


def test_profiles_are_isolated_per_request(tmp_path):
    manager = _manager(tmp_path)
    first = manager.create("req-0001")
    second = manager.create("req-0002")
    assert first.path != second.path
    assert first.path.name == "request-req-0001"
    assert second.path.name == "request-req-0002"

    manager.destroy("req-0001")
    assert not first.path.exists()
    assert second.path.exists()


def test_a_profile_cannot_be_reused_for_another_request(tmp_path):
    manager = _manager(tmp_path)
    first = manager.create("req-0001")
    (first.path / MARKER).write_text(json.dumps({"request_id": "req-0002"}))
    with pytest.raises(ProfileConflict) as caught:
        manager.create("req-0001")
    assert caught.value.code == "SESSION_CONFLICT"


def test_damaged_marker_is_rejected(tmp_path):
    manager = _manager(tmp_path)
    profile = manager.create("req-0001")
    (profile.path / MARKER).write_text("not json")
    with pytest.raises(ProfileConflict):
        manager.recover("req-0001")


def test_unsafe_request_ids_are_rejected(tmp_path):
    manager = _manager(tmp_path)
    with pytest.raises(InvalidRequestId):
        manager.create("../escape")
    with pytest.raises(InvalidRequestId):
        manager.create("")


def test_only_one_profile_is_active_at_a_time(tmp_path):
    manager = _manager(tmp_path)
    manager.acquire("req-0001")
    with pytest.raises(ProfileBusy):
        manager.acquire("req-0002")
    manager.release("req-0001")
    assert manager.acquire("req-0002").request_id == "req-0002"
    manager.release("req-0002")


def test_an_active_profile_cannot_be_destroyed(tmp_path):
    manager = _manager(tmp_path)
    manager.acquire("req-0001")
    with pytest.raises(ProfileBusy):
        manager.destroy("req-0001")
