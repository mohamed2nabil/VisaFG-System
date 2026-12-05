"""The local mock provider used by every test and demo (D-023).

Nothing here describes the real provider: the site map, slots, and form fields
are invented synthetic data.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from urllib.parse import quote

from visafg.common.normalization import normalize_center

DEFAULT_FIELDS = {
    "full_name": "#full-name",
    "passport_number": "#passport-number",
    "date_of_birth": "#date-of-birth",
    "nationality": "#nationality",
    "phone": "#phone",
    "verification_code": "#verification-code",
}
FINAL_CONTROL = "#final-confirm"
CHALLENGE_MARKERS = ("#challenge", "data-challenge")


@dataclass(frozen=True)
class MockSlot:
    center: str
    day: str
    at: str
    kind: str = "appointment"


@dataclass
class MockSite:
    provider: str = "mock"
    centers: tuple[str, ...] = (
        "Synthetic Center",
        "Second Synthetic Center",
        "Challenge Center",
    )
    challenge_centers: tuple[str, ...] = ("Challenge Center",)
    slots: tuple[MockSlot, ...] = (
        MockSlot("Synthetic Center", "2027-01-11", "09:00"),
        MockSlot("Synthetic Center", "2027-01-11", "10:30"),
        MockSlot("Synthetic Center", "2027-01-12", "08:15"),
        MockSlot("Second Synthetic Center", "2027-01-11", "11:00"),
    )
    fields: dict[str, str] = field(default_factory=lambda: dict(DEFAULT_FIELDS))
    final_control: str = FINAL_CONTROL
    challenge: bool = False

    def known_centers(self) -> set[str]:
        return {normalize_center(center) for center in self.centers}

    def is_known(self, center: str) -> bool:
        return normalize_center(center) in self.known_centers()

    def is_challenged(self, center: str) -> bool:
        return self.challenge or normalize_center(center) in {
            normalize_center(value) for value in self.challenge_centers
        }

    def availability(self, center: str, day: str | None = None) -> list[MockSlot]:
        key = normalize_center(center)
        slots = [
            slot
            for slot in self.slots
            if normalize_center(slot.center) == key and (day is None or slot.day == day)
        ]
        return sorted(slots, key=lambda slot: (slot.day, slot.at))

    def site_map(self, base_url: str) -> dict:
        base = base_url.rstrip("/")
        return {
            "provider": self.provider,
            "centers": {
                center: f"{base}/centers/{quote(center, safe='')}" for center in self.centers
            },
            "fields": dict(self.fields),
            "challenge_markers": list(CHALLENGE_MARKERS),
            "final_control": self.final_control,
        }
