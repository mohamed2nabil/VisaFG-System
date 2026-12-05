"""T7.2 — adapter contract and in-process mock behavior."""
from __future__ import annotations

import pytest

from visafg.agent.provider import (
    AvailabilityPreference,
    FieldAmbiguous,
    InvalidVerificationCode,
    LocalMockProvider,
    ProviderChallenge,
    ProviderNotConfigured,
)


def test_any_available_returns_normalized_slots():
    provider = LocalMockProvider()
    slots = provider.check_availability("Synthetic Center", AvailabilityPreference())
    assert [(slot.day, slot.at) for slot in slots] == [
        ("2027-01-11", "09:00"),
        ("2027-01-11", "10:30"),
        ("2027-01-12", "08:15"),
    ]
    assert {slot.provider for slot in slots} == {"mock"}
    assert {slot.center for slot in slots} == {"Synthetic Center"}


def test_chosen_date_filters_slots():
    provider = LocalMockProvider()
    slots = provider.check_availability(
        "Synthetic Center", AvailabilityPreference("chosen_date", "2027-01-12")
    )
    assert [(slot.day, slot.at) for slot in slots] == [("2027-01-12", "08:15")]


def test_unknown_center_is_a_typed_stop_condition():
    provider = LocalMockProvider()
    with pytest.raises(ProviderNotConfigured) as caught:
        provider.check_availability("Unknown Center", AvailabilityPreference())
    assert caught.value.code == "PROVIDER_NOT_CONFIGURED"
    assert caught.value.retryable is False


def test_challenge_center_never_retries():
    provider = LocalMockProvider()
    with pytest.raises(ProviderChallenge) as caught:
        provider.check_availability("Challenge Center", AvailabilityPreference())
    assert caught.value.code == "PROVIDER_CHALLENGE"


def test_prepare_form_never_activates_the_final_control():
    provider = LocalMockProvider()
    prepared = provider.prepare_form(
        object(),
        {"full_name": "Synthetic Person", "passport_number": "A1234567"},
    )
    assert prepared.fields_filled == ("full_name", "passport_number")
    assert prepared.final_control_selector == "#final-confirm"
    assert prepared.final_control_activated is False


def test_unmapped_form_field_is_ambiguous():
    provider = LocalMockProvider()
    with pytest.raises(FieldAmbiguous) as caught:
        provider.prepare_form(object(), {"unknown_field": "value"})
    assert caught.value.code == "FIELD_AMBIGUOUS"


def test_verification_code_is_validated_but_not_retained():
    provider = LocalMockProvider()
    with pytest.raises(InvalidVerificationCode):
        provider.enter_code(object(), "12ab")
    assert provider.enter_code(object(), "123456") is None
    assert "123456" not in repr(vars(provider))


def test_site_map_lists_only_declared_centers():
    provider = LocalMockProvider()
    site_map = provider.site_map("http://127.0.0.1:8765")
    assert site_map.url_for("synthetic   CENTER").startswith("http://127.0.0.1:8765/centers/")
    with pytest.raises(ProviderNotConfigured):
        site_map.url_for("Some Other Center")
