"""Browser-driven mock adapter: availability, visible preparation, in-session code entry.

The adapter never clicks the provider's final control and never contacts a real
provider (D-023, D-031).
"""
from __future__ import annotations

from collections.abc import Mapping

from playwright.sync_api import Error as PlaywrightError

from visafg.agent.browser.forms import (
    assert_final_control_intact,
    detect_challenge,
    fill_approved_fields,
)
from visafg.agent.provider.base import (
    AvailabilityPreference,
    AvailabilitySlot,
    FieldAmbiguous,
    PreparedForm,
    ProviderChallenge,
    ProviderNotConfigured,
    ProviderUnavailable,
    SiteMap,
)


class BrowserMockProvider:
    name = "mock"

    def __init__(self, site_map: SiteMap) -> None:
        self.site_map = site_map

    def check_availability(
        self, session, center: str, preference: AvailabilityPreference
    ) -> list[AvailabilitySlot]:
        base = self.site_map.url_for(center).rstrip("/")
        params = {"date": preference.day} if preference.day else {}
        response = session.page.context.request.get(f"{base}/availability.json", params=params)
        if response.status == 403:
            raise ProviderChallenge("The mock center presented a challenge; manual action is required.")
        if response.status == 404:
            raise ProviderNotConfigured(f"Center '{center}' is not available in the mock.")
        body = response.json()
        return [
            AvailabilitySlot(
                provider=self.name,
                center=body["center"],
                day=slot["day"],
                at=slot["at"],
                kind=slot.get("kind", "appointment"),
            )
            for slot in body.get("slots", [])
        ]

    def prepare_form(self, session, request_payload: Mapping) -> PreparedForm:
        center = str(request_payload.get("center") or "")
        if not center:
            raise FieldAmbiguous("A center is required to open the approved form.")
        url = self.site_map.url_for(center).rstrip("/") + "/form"
        page = session.page
        try:
            response = page.goto(url, wait_until="domcontentloaded")
        except PlaywrightError as exc:
            raise ProviderUnavailable("The form could not be reached; retry with backoff.") from exc
        if response is not None and response.status in {401, 403, 429}:
            raise ProviderChallenge("The form is gated by a provider control; manual action is required.")
        detect_challenge(page, self.site_map)
        values = {key: value for key, value in request_payload.items() if key != "center"}
        filled = fill_approved_fields(page, values, self.site_map)
        selector = assert_final_control_intact(page, self.site_map)
        return PreparedForm(
            fields_filled=filled,
            final_control_selector=selector,
            final_control_activated=False,
        )

    def enter_code(self, session, code: str) -> None:
        selector = self.site_map.field_selectors.get("verification_code")
        if selector is None:
            raise FieldAmbiguous("No approved verification-code field exists in the site map.")
        locator = session.page.locator(selector)
        if locator.count() != 1:
            raise FieldAmbiguous("The verification-code field is missing or ambiguous.")
        try:
            locator.fill(code.strip())
        except PlaywrightError as exc:
            raise ProviderUnavailable("The verification code could not be entered.") from exc
        # The page is left untouched: submitting it is the owner's manual action.
