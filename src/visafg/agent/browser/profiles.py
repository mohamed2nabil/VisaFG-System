"""Request-scoped browser profiles (T8.1, FR-021/FR-022).

Each request owns exactly one profile directory. A marker file binds the
directory to its request id, so a profile can never be silently reused for a
different request. No applicant data is written by the manager.
"""
from __future__ import annotations

import json
import os
import re
import shutil
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

MARKER = ".visafg-profile.json"
_REQUEST_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


class ProfileError(Exception):
    code = "PROFILE_ERROR"

    def __init__(self, message: str) -> None:
        super().__init__(message)


class InvalidRequestId(ProfileError):
    code = "INVALID_REQUEST_ID"


class ProfileConflict(ProfileError):
    code = "SESSION_CONFLICT"


class ProfileNotFound(ProfileError):
    code = "SESSION_NOT_FOUND"


class ProfileBusy(ProfileError):
    code = "SESSION_BUSY"


@dataclass(frozen=True)
class RequestProfile:
    request_id: str
    path: Path


class ProfileManager:
    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self._active: set[str] = set()

    def path_for(self, request_id: str) -> Path:
        if not _REQUEST_ID.match(request_id):
            raise InvalidRequestId("The request id is not safe to use as a profile name.")
        return self.root / f"request-{request_id}"

    def create(self, request_id: str) -> RequestProfile:
        path = self.path_for(request_id)
        owner = self._owner(path)
        if owner is not None and owner != request_id:
            raise ProfileConflict(
                f"That profile belongs to a different request ('{owner}'); use a fresh request."
            )
        path.mkdir(parents=True, exist_ok=True)
        _chmod(path, 0o700)
        if owner is None:
            self._write_marker(path, request_id)
        return RequestProfile(request_id=request_id, path=path)

    def recover(self, request_id: str) -> RequestProfile:
        path = self.path_for(request_id)
        owner = self._owner(path)
        if owner is None:
            raise ProfileNotFound("No profile exists for that request.")
        if owner != request_id:
            raise ProfileConflict("That profile belongs to a different request.")
        return RequestProfile(request_id=request_id, path=path)

    def exists(self, request_id: str) -> bool:
        return self._owner(self.path_for(request_id)) is not None

    def acquire(self, request_id: str) -> RequestProfile:
        if self._active and request_id not in self._active:
            raise ProfileBusy("Another request profile is already active on this agent.")
        profile = self.create(request_id)
        self._active.add(request_id)
        return profile

    def release(self, request_id: str) -> None:
        self._active.discard(request_id)

    def destroy(self, request_id: str) -> None:
        if request_id in self._active:
            raise ProfileBusy("Close the browser session before destroying its profile.")
        path = self.path_for(request_id)
        if path.exists():
            shutil.rmtree(path)

    def _owner(self, path: Path) -> str | None:
        marker = path / MARKER
        if not marker.exists():
            return None
        try:
            data = json.loads(marker.read_text(encoding="utf-8"))
            owner = str(data["request_id"])
        except (OSError, ValueError, KeyError, TypeError):
            raise ProfileConflict("The profile marker is damaged; destroy and recreate it.") from None
        if owner != path.name.removeprefix("request-"):
            raise ProfileConflict("The profile marker does not match its directory.")
        return owner

    def _write_marker(self, path: Path, request_id: str) -> None:
        marker = path / MARKER
        temporary = marker.with_name(marker.name + ".tmp")
        temporary.write_text(
            json.dumps(
                {"request_id": request_id, "created_at": datetime.now(UTC).isoformat()}
            ),
            encoding="utf-8",
        )
        _chmod(temporary, 0o600)
        os.replace(temporary, marker)


def _chmod(path: Path, mode: int) -> None:
    try:
        os.chmod(path, mode)
    except OSError:
        pass
