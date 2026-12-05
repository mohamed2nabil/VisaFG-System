"""T8.2–T8.4 — visible preparation, stable labels, and manual-gate stop conditions."""
from __future__ import annotations

import threading

import pytest

from visafg.agent.browser.profiles import ProfileManager
from visafg.agent.browser.session import BrowserSession
from visafg.agent.provider import (
    AvailabilityPreference,
    FieldAmbiguous,
    ProviderChallenge,
    ProviderUnavailable,
    SiteMap,
    UncertainOutcome,
)
from visafg.agent.provider.browser import BrowserMockProvider
from visafg.mockprovider.server import create_server
from visafg.mockprovider.site import MockSite

pytestmark = pytest.mark.browser


def _chromium_installed() -> bool:
    from pathlib import Path

    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as playwright:
            return Path(playwright.chromium.executable_path).exists()
    except Exception:
        return False


if not _chromium_installed():
    pytest.skip(
        "Playwright Chromium is not installed; run `playwright install chromium`.",
        allow_module_level=True,
    )


@pytest.fixture
def mock_backend():
    servers = []

    def _start(site: MockSite | None = None) -> tuple[str, MockSite]:
        site = site or MockSite()
        server = create_server("127.0.0.1", 0, site)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        servers.append((server, thread))
        return f"http://127.0.0.1:{server.server_address[1]}", site

    yield _start

    for server, thread in servers:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def _session(tmp_path, request_id: str = "req-browser-1") -> tuple[ProfileManager, BrowserSession]:
    manager = ProfileManager(tmp_path / "profiles")
    profile = manager.acquire(request_id)
    return manager, BrowserSession(profile, headless=True)


def test_availability_via_the_browser_context(tmp_path, mock_backend):
    base, site = mock_backend()
    site_map = SiteMap.from_mapping(site.site_map(base))
    provider = BrowserMockProvider(site_map)
    manager, session = _session(tmp_path)
    try:
        with session:
            slots = provider.check_availability(
                session, "Synthetic Center", AvailabilityPreference()
            )
        assert [(slot.day, slot.at) for slot in slots] == [
            ("2027-01-11", "09:00"),
            ("2027-01-11", "10:30"),
            ("2027-01-12", "08:15"),
        ]
    finally:
        manager.release("req-browser-1")

    # Reopening the same request recovers the same profile.
    with BrowserSession(manager.recover("req-browser-1"), headless=True) as reopened:
        reopened.open().goto(base + "/health")
        assert reopened.page.inner_text("body") == '{"status": "ok"}'


def test_form_fills_stable_labels_and_never_submits(tmp_path, mock_backend):
    base, site = mock_backend()
    site_map = SiteMap.from_mapping(site.site_map(base))
    provider = BrowserMockProvider(site_map)
    manager, session = _session(tmp_path, "req-browser-2")
    posts = []
    try:
        with session:
            def record(request):
                if request.method == "POST":
                    posts.append(request.method)

            session.page.on("request", record)
            prepared = provider.prepare_form(
                session,
                {
                    "center": "Synthetic Center",
                    "full_name": "Synthetic Applicant",
                    "passport_number": "A1234567",
                    "nationality": "Synthetic",
                },
            )
            assert prepared.fields_filled == ("full_name", "passport_number", "nationality")
            assert prepared.final_control_selector == "#final-confirm"
            assert prepared.final_control_activated is False
            assert session.page.url.endswith("/form")
            assert session.page.input_value("#full-name") == "Synthetic Applicant"
            assert session.page.input_value("#passport-number") == "A1234567"
    finally:
        manager.release("req-browser-2")
    assert posts == []


def test_code_entry_stays_in_the_same_session_and_page(tmp_path, mock_backend):
    base, site = mock_backend()
    site_map = SiteMap.from_mapping(site.site_map(base))
    provider = BrowserMockProvider(site_map)
    manager, session = _session(tmp_path, "req-browser-3")
    try:
        with session:
            provider.prepare_form(session, {"center": "Synthetic Center"})
            provider.enter_code(session, "123456")
            assert session.page.input_value("#verification-code") == "123456"
            assert session.page.url.endswith("/form")
    finally:
        manager.release("req-browser-3")


def test_challenge_page_is_a_manual_stop(tmp_path, mock_backend):
    base, site = mock_backend(MockSite(challenge=True))
    site_map = SiteMap.from_mapping(site.site_map(base))
    provider = BrowserMockProvider(site_map)
    manager, session = _session(tmp_path, "req-browser-4")
    try:
        with session:
            with pytest.raises(ProviderChallenge) as caught:
                provider.prepare_form(session, {"center": "Synthetic Center"})
        assert caught.value.code == "PROVIDER_CHALLENGE"
    finally:
        manager.release("req-browser-4")


def test_ambiguous_field_is_rejected(tmp_path, mock_backend):
    base, site = mock_backend()
    mapping = site.site_map(base)
    mapping["fields"] = {"full_name": "input"}
    site_map = SiteMap.from_mapping(mapping)
    provider = BrowserMockProvider(site_map)
    manager, session = _session(tmp_path, "req-browser-5")
    try:
        with session:
            with pytest.raises(FieldAmbiguous) as caught:
                provider.prepare_form(
                    session, {"center": "Synthetic Center", "full_name": "Synthetic"}
                )
        assert caught.value.code == "FIELD_AMBIGUOUS"
    finally:
        manager.release("req-browser-5")


def test_missing_final_control_is_an_uncertain_outcome(tmp_path, mock_backend):
    base, site = mock_backend()
    mapping = site.site_map(base)
    mapping["final_control"] = "#does-not-exist"
    site_map = SiteMap.from_mapping(mapping)
    provider = BrowserMockProvider(site_map)
    manager, session = _session(tmp_path, "req-browser-6")
    try:
        with session:
            with pytest.raises(UncertainOutcome) as caught:
                provider.prepare_form(
                    session, {"center": "Synthetic Center", "full_name": "Synthetic"}
                )
        assert caught.value.code == "UNCERTAIN_OUTCOME"
    finally:
        manager.release("req-browser-6")


def test_navigation_crash_is_retryable(tmp_path):
    site_map = SiteMap.from_mapping(
        {
            "provider": "mock",
            "centers": {"Synthetic Center": "http://127.0.0.1:1"},
            "fields": {"full_name": "#full-name"},
            "challenge_markers": (),
            "final_control": "#final-confirm",
        }
    )
    provider = BrowserMockProvider(site_map)
    manager, session = _session(tmp_path, "req-browser-7")
    try:
        with session:
            with pytest.raises(ProviderUnavailable) as caught:
                provider.prepare_form(session, {"center": "Synthetic Center"})
        assert caught.value.code == "PROVIDER_UNAVAILABLE"
        assert caught.value.retryable is True
    finally:
        manager.release("req-browser-7")
