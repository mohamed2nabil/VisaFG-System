"""T4.1 — configuration, crypto, and redaction (NFR-002, NFR-005)."""
import base64
import logging

import pytest
from cryptography.exceptions import InvalidTag

from visafg.common import crypto
from visafg.common.config import ConfigError, Settings
from visafg.common.logging import JsonFormatter
from visafg.common.redaction import mask_passport, mask_phone, redact_mapping, scrub_text

KEY = base64.b64encode(b"1" * 32).decode()


def _formatter_output(record):
    return JsonFormatter().format(record)


# --- configuration / secrets boundary -------------------------------------


def test_settings_require_a_valid_data_key():
    with pytest.raises(ConfigError, match="VISAFG_DATA_KEY"):
        Settings.from_env({})
    with pytest.raises(ConfigError):
        Settings.from_env({"VISAFG_DATA_KEY": base64.b64encode(b"short").decode()})
    with pytest.raises(ConfigError):
        Settings.from_env({"VISAFG_DATA_KEY": "not base64!!"})


def test_settings_read_from_environment_only():
    settings = Settings.from_env({"VISAFG_DATA_KEY": KEY, "VISAFG_DATABASE_URL": "sqlite:///x.db"})
    assert settings.data_key == b"1" * 32
    assert settings.database_url == "sqlite:///x.db"


# --- passwords and tokens ---------------------------------------------------


def test_password_hash_verifies_and_rejects():
    stored = crypto.hash_password("synthetic-passphrase")
    assert "synthetic-passphrase" not in stored
    assert crypto.verify_password("synthetic-passphrase", stored)
    assert not crypto.verify_password("wrong", stored)
    assert not crypto.verify_password("x", "garbage")
    assert crypto.hash_password("a") != crypto.hash_password("a")  # salted


def test_token_is_stored_only_as_hash():
    token = crypto.new_token()
    assert crypto.token_hash(token) == crypto.token_hash(token)
    assert token not in crypto.token_hash(token)


# --- field encryption -------------------------------------------------------


def test_field_encryption_round_trip_and_binding():
    key = b"1" * 32
    token = crypto.encrypt_field(key, "SYNTHETIC123", "person:1:passport_number")
    assert "SYNTHETIC123" not in token
    assert crypto.decrypt_field(key, token, "person:1:passport_number") == "SYNTHETIC123"
    with pytest.raises(InvalidTag):
        crypto.decrypt_field(b"2" * 32, token, "person:1:passport_number")  # wrong key
    with pytest.raises(InvalidTag):
        crypto.decrypt_field(key, token, "person:2:passport_number")  # copied to another row
    assert crypto.encrypt_field(key, "A", "x") != crypto.encrypt_field(key, "A", "x")  # random nonce


# --- redaction --------------------------------------------------------------


def test_sensitive_keys_are_redacted_but_machine_codes_are_not():
    out = redact_mapping(
        {"code": "482913", "otp": "482913", "agent_token": "t", "nested": {"passport_number": "X1234567"}}
    )
    assert out == {"code": "[REDACTED]", "otp": "[REDACTED]", "agent_token": "[REDACTED]",
                   "nested": {"passport_number": "[REDACTED]"}}
    assert redact_mapping({"error_code": "PROVIDER_CHALLENGE"})["error_code"] == "PROVIDER_CHALLENGE"


def test_text_scrubber_removes_otp_token_and_phone():
    assert scrub_text("typing code 482913 now") == "typing code [REDACTED-NUM] now"
    assert scrub_text("Authorization: Bearer abc.def-ghi") == "Authorization: Bearer [REDACTED]"
    assert scrub_text("sms from +201234567890") == "sms from [REDACTED-PHONE]"
    assert scrub_text("sms from 482913") == "sms from [REDACTED-NUM]"


def test_text_scrubber_keeps_identifiers_usable():
    assert scrub_text("2026-12-05T10:20:30.123456Z") == "2026-12-05T10:20:30.123456Z"
    request_id = "3f2a9c1e-7b4d-4e0a-9c11-5d6f7a8b9c0d"
    assert scrub_text(f"request {request_id}") == f"request {request_id}"
    health = "GET http://127.0.0.1:8000/api/v1/health -> 200"
    assert scrub_text(health) == health


def test_masks_never_reveal_the_full_value():
    assert mask_phone("+201234567890") == "+••••••7890"
    assert mask_passport("A1234567") == "••••••67"
    assert "1234567" not in mask_passport("A1234567")


# --- log output -------------------------------------------------------------

def test_log_lines_never_contain_secrets(caplog):
    logger = logging.getLogger("t411")
    logger.warning("got code %s for window 3f2a9c1e", "482913", extra={"otp": "482913", "agent_token": "abc"})
    try:
        raise RuntimeError("failed for Bearer xyz.token and +201234567890")
    except RuntimeError:
        logger.exception("provider call failed")
    text = "\n".join(_formatter_output(r) for r in caplog.records)
    assert "482913" not in text
    assert "abc" not in text
    assert "xyz.token" not in text
    assert "201234567890" not in text
    assert "3f2a9c1e" in text
