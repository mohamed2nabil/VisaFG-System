"""Stable normalization shared by the agent adapter and the backend (FR-018)."""
from __future__ import annotations

import re
from datetime import date, time

_TIME = re.compile(r"^(?P<hour>\d{1,2}):(?P<minute>\d{2})(?::(?P<second>\d{2}))?$")


def normalize_text(value: str) -> str:
    return " ".join(value.split()).casefold()


def normalize_center(center: str) -> str:
    return normalize_text(center)


def normalize_day(value: str) -> str:
    return date.fromisoformat(value).isoformat()


def normalize_time(value: str) -> str:
    match = _TIME.match(value.strip())
    if match is None:
        raise ValueError(f"Invalid time '{value}'.")
    parsed = time(int(match["hour"]), int(match["minute"]))
    return parsed.strftime("%H:%M")


def slot_key(provider: str, center: str, day: str, at: str, kind: str = "appointment") -> str:
    return "|".join(
        (
            normalize_text(provider),
            normalize_center(center),
            normalize_day(day),
            normalize_time(at),
            normalize_text(kind),
        )
    )
