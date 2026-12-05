"""The only provider surface the agent may use (D-023).

An adapter observes availability, prepares approved form fields, and enters a
verification code into the same request's session. It can never activate the
provider's final control and never attempts to evade a control.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Protocol

from visafg.common.normalization import normalize_center


@dataclass(frozen=True)
class AvailabilitySlot:
    provider: str
    center: str
    day: str
    at: str
    kind: str = "appointment"


@dataclass(frozen=True)
class AvailabilityPreference:
    mode: str = "any_available"
    day: str | None = None

    def __post_init__(self) -> None:
        if self.mode not in {"any_available", "chosen_date"}:
            raise ValueError(f"Unknown availability preference '{self.mode}'.")
        if self.mode == "chosen_date" and not self.day:
            raise ValueError("A chosen-date preference requires a day.")


@dataclass(frozen=True)
class PreparedForm:
    fields_filled: tuple[str, ...]
    final_control_selector: str
    final_control_activated: bool = False


class ProviderError(Exception):
    """A typed provider stop condition (provider-research.md)."""

    code = "PROVIDER_ERROR"
    retryable = False

    def __init__(self, message: str) -> None:
        super().__init__(message)


class ProviderChallenge(ProviderError):
    code = "PROVIDER_CHALLENGE"


class RateLimited(ProviderError):
    code = "RATE_LIMITED"


class ProviderNotConfigured(ProviderError):
    code = "PROVIDER_NOT_CONFIGURED"


class FieldAmbiguous(ProviderError):
    code = "FIELD_AMBIGUOUS"


class ProviderUnavailable(ProviderError):
    code = "PROVIDER_UNAVAILABLE"
    retryable = True


class UncertainOutcome(ProviderError):
    code = "UNCERTAIN_OUTCOME"


class InvalidVerificationCode(ProviderError):
    code = "INVALID_VERIFICATION_CODE"


@dataclass(frozen=True)
class SiteMap:
    """Declarative configuration; no provider page behaviour is hard-coded in the agent."""

    provider: str
    center_urls: Mapping[str, str]
    field_selectors: Mapping[str, str]
    challenge_markers: tuple[str, ...]
    final_control_selector: str

    @classmethod
    def from_mapping(cls, data: Mapping) -> SiteMap:
        return cls(
            provider=str(data["provider"]),
            center_urls={normalize_center(k): str(v) for k, v in data["centers"].items()},
            field_selectors={str(k): str(v) for k, v in data.get("fields", {}).items()},
            challenge_markers=tuple(str(v) for v in data.get("challenge_markers", ())),
            final_control_selector=str(data["final_control"]),
        )

    def url_for(self, center: str) -> str:
        try:
            return self.center_urls[normalize_center(center)]
        except KeyError:
            raise ProviderNotConfigured(f"Center '{center}' is not in the approved site map.") from None


class ProviderAdapter(Protocol):
    name: str

    def check_availability(
        self, center: str, preference: AvailabilityPreference
    ) -> list[AvailabilitySlot]: ...

    def prepare_form(self, session: object, request_payload: Mapping) -> PreparedForm: ...

    def enter_code(self, session: object, code: str) -> None: ...
