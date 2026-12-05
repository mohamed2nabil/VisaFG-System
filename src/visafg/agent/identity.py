"""Protected local agent identity (T5.1).

The bearer token is never printed and never stored in a world-readable file. On
Windows the file is DPAPI-protected; on other platforms it is mode 0600 with no
applicant data on disk. The Windows DPAPI path is not exercised on this build machine.
"""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

from visafg.common.config import AgentSettings, ConfigError

_DPAPI_MARKER = b"VFG1D\n"
_PLAIN_MARKER = b"VFG1P\n"


@dataclass(frozen=True)
class AgentIdentity:
    backend_url: str
    agent_id: str
    token: str


def default_state_dir() -> Path:
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return Path(base) / "VisaFG" / "agent"
    return Path.home() / ".visafg" / "agent"


def identity_path(settings: AgentSettings) -> Path:
    return settings.state_dir / "identity.bin"


def save_identity(settings: AgentSettings, identity: AgentIdentity) -> None:
    settings.state_dir.mkdir(parents=True, exist_ok=True)
    _chmod(settings.state_dir, 0o700)
    payload = json.dumps(asdict(identity)).encode("utf-8")
    if os.name == "nt":
        data = _DPAPI_MARKER + _dpapi_protect(payload)
    else:
        data = _PLAIN_MARKER + payload
    path = identity_path(settings)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(data)
    _chmod(temporary, 0o600)
    os.replace(temporary, path)


def load_identity(settings: AgentSettings) -> AgentIdentity:
    path = identity_path(settings)
    if not path.exists():
        raise ConfigError("This agent is not enrolled. Run `visafg-agent enroll` first.")
    data = path.read_bytes()
    if data.startswith(_DPAPI_MARKER):
        if os.name != "nt":
            raise ConfigError("This identity file was protected on Windows and cannot be read here.")
        raw = _dpapi_unprotect(data[len(_DPAPI_MARKER) :])
    elif data.startswith(_PLAIN_MARKER):
        raw = data[len(_PLAIN_MARKER) :]
    else:
        raise ConfigError("The agent identity file is not recognized.")
    try:
        values = json.loads(raw)
        return AgentIdentity(
            backend_url=str(values["backend_url"]),
            agent_id=str(values["agent_id"]),
            token=str(values["token"]),
        )
    except (ValueError, KeyError, TypeError) as exc:
        raise ConfigError("The agent identity file is damaged; enroll again.") from exc


def _chmod(path: Path, mode: int) -> None:
    try:
        os.chmod(path, mode)
    except OSError:
        pass


def _dpapi_protect(data: bytes) -> bytes:
    import ctypes
    from ctypes import wintypes

    class DataBlob(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    buffer = ctypes.create_string_buffer(data, len(data))
    source = DataBlob(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char)))
    target = DataBlob()
    crypt32 = ctypes.windll.crypt32
    if not crypt32.CryptProtectData(
        ctypes.byref(source), "VisaFG agent identity", None, None, None, 0, ctypes.byref(target)
    ):
        raise OSError("Windows DPAPI could not protect the agent identity.")
    try:
        return ctypes.string_at(target.pbData, target.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(target.pbData)


def _dpapi_unprotect(data: bytes) -> bytes:
    import ctypes
    from ctypes import wintypes

    class DataBlob(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    buffer = ctypes.create_string_buffer(data, len(data))
    source = DataBlob(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char)))
    target = DataBlob()
    crypt32 = ctypes.windll.crypt32
    if not crypt32.CryptUnprotectData(
        ctypes.byref(source), None, None, None, None, 0, ctypes.byref(target)
    ):
        raise OSError("Windows DPAPI could not read the agent identity.")
    try:
        return ctypes.string_at(target.pbData, target.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(target.pbData)
