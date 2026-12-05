"""Stable-label form filling that stops before the final control (T8.2–T8.3)."""
from __future__ import annotations

from collections.abc import Mapping

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page

from visafg.agent.provider.base import (
    FieldAmbiguous,
    ProviderChallenge,
    ProviderUnavailable,
    SiteMap,
    UncertainOutcome,
)


def detect_challenge(page: Page, site_map: SiteMap) -> None:
    for marker in site_map.challenge_markers:
        try:
            if page.query_selector(marker) is not None:
                raise ProviderChallenge("The mock center presented a challenge; manual action is required.")
        except PlaywrightError:
            continue


def fill_approved_fields(page: Page, values: Mapping, site_map: SiteMap) -> tuple[str, ...]:
    filled = []
    for name, value in values.items():
        selector = site_map.field_selectors.get(str(name))
        if selector is None:
            raise FieldAmbiguous(f"Field '{name}' is not in the approved site map.")
        locator = page.locator(selector)
        try:
            count = locator.count()
        except PlaywrightError as exc:
            raise ProviderUnavailable("The form could not be inspected.") from exc
        if count != 1:
            raise FieldAmbiguous(
                f"Field '{name}' matched {count} controls; exactly one is required."
            )
        try:
            locator.fill("" if value is None else str(value))
        except PlaywrightError as exc:
            raise ProviderUnavailable(f"Field '{name}' could not be filled.") from exc
        filled.append(str(name))
    return tuple(filled)


def assert_final_control_intact(page: Page, site_map: SiteMap) -> str:
    """Require the final control to exist exactly once, and never touch it."""
    locator = page.locator(site_map.final_control_selector)
    try:
        count = locator.count()
    except PlaywrightError as exc:
        raise ProviderUnavailable("The final control could not be inspected.") from exc
    if count != 1:
        raise UncertainOutcome(
            "The final control is missing or ambiguous; the outcome cannot be confirmed."
        )
    return site_map.final_control_selector
