"""In-process adapter over the mock site (D-023).

This is the contract proof used by tests; the visible browser adapter for the
same mock page arrives in Phase 8. No provider is contacted.
"""
from __future__ import annotations

from collections.abc import Mapping

from visafg.agent.provider.base import (
    AvailabilityPreference,
    AvailabilitySlot,
    FieldAmbiguous,
    InvalidVerificationCode,
    PreparedForm,
    ProviderChallenge,
    ProviderNotConfigured,
    SiteMap,
)
from visafg.mockprovider.site import MockSite


class LocalMockProvider:
    name = "mock"

    def __init__(self, site: MockSite | None = None) -> None:
        self.site = site or MockSite()

    def site_map(self, base_url: str = "http://127.0.0.1:8765") -> SiteMap:
        return SiteMap.from_mapping(self.site.site_map(base_url))

    def check_availability(
        self, center: str, preference: AvailabilityPreference
    ) -> list[AvailabilitySlot]:
        if not self.site.is_known(center):
            raise ProviderNotConfigured(f"Center '{center}' is not in the approved site map.")
        if self.site.is_challenged(center):
            raise ProviderChallenge("The mock center presented a challenge; manual action is required.")
        day = preference.day if preference.mode == "chosen_date" else None
        return [
            AvailabilitySlot(
                provider=self.name,
                center=slot.center,
                day=slot.day,
                at=slot.at,
                kind=slot.kind,
            )
            for slot in self.site.availability(center, day)
        ]

    def prepare_form(self, session: object, request_payload: Mapping) -> PreparedForm:
        unknown = set(request_payload) - set(self.site.fields)
        if unknown:
            raise FieldAmbiguous(
                f"Unmapped form field(s): {', '.join(sorted(unknown))}."
            )
        return PreparedForm(
            fields_filled=tuple(sorted(request_payload)),
            final_control_selector=self.site.final_control,
            final_control_activated=False,
        )

    def enter_code(self, session: object, code: str) -> None:
        cleaned = code.strip()
        if not cleaned.isdigit() or len(cleaned) != 6:
            raise InvalidVerificationCode("The verification code is not in the expected format.")
        # The code is used in-memory only; it is never stored or logged (FR-028).
