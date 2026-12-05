"""Redaction helpers. Two layers: key-based redaction for structured data, text scrubbing as a safety net."""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

REDACTED = "[REDACTED]"

# Exact names that always hold a secret. Machine codes are named `*_code`/`error_code`, never `code`.
SENSITIVE_KEYS = frozenset(
    {
        "code",
        "otp",
        "password",
        "new_password",
        "current_password",
        "token",
        "agent_token",
        "device_token",
        "session_token",
        "enrollment_code",
        "authorization",
        "cookie",
        "set_cookie",
        "passport_number",
        "phone",
        "phone_number",
        "phone_e164",
        "body",
        "sms_body",
        "data_key",
        "secret",
    }
)
SENSITIVE_PARTS = ("password", "passwd", "token", "secret", "passport", "authorization", "cookie")

_TEXT_RULES = [
    (re.compile(r"(?i)bearer\s+\S+"), "Bearer [REDACTED]"),
    (re.compile(r"\+\d{6,15}"), "[REDACTED-PHONE]"),
    # A standalone 4-8 digit run: OTPs, but also ports or years. Over-redacting is the safe failure.
    (re.compile(r"(?<![\w.:+/-])\d{4,8}(?![\w.-])"), "[REDACTED-NUM]"),
]


def is_sensitive_key(key: Any) -> bool:
    name = str(key).lower()
    return name in SENSITIVE_KEYS or any(part in name for part in SENSITIVE_PARTS)


def redact_value(key: Any, value: Any) -> Any:
    return REDACTED if is_sensitive_key(key) and value not in (None, "") else value


def redact_mapping(mapping: Mapping[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in mapping.items():
        if is_sensitive_key(key):
            out[key] = REDACTED
        elif isinstance(value, Mapping):
            out[key] = redact_mapping(value)
        else:
            out[key] = value
    return out


def scrub_text(text: str) -> str:
    for pattern, replacement in _TEXT_RULES:
        text = pattern.sub(replacement, text)
    return text


def mask_tail(value: str, keep: int) -> str:
    """`••••1234`: enough to recognise a value, never enough to use it."""
    tail = value[-keep:] if len(value) > keep else ""
    return "•" * 6 + tail


def mask_phone(value: str) -> str:
    return "+" + mask_tail(value.lstrip("+"), 4)


def mask_passport(value: str) -> str:
    return mask_tail(value, 2)
