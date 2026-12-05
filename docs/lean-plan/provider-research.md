# Provider Integration Boundary

Status: boundary defined; the real provider surface is `OPEN` (D-023).

## What was and was not done

No request was sent to `https://appointment.visafg.com/`. No page, endpoint, selector, or limit of that site was inspected, and none is assumed in code. All checks use the local mock provider.

## Authorized scope

The client confirms the intended use and operating method are authorized (D-009). The system still respects actual site limits and never evades a control (constitution principles 1–2).

## Adapter contract

`src/visafg/agent/provider/base.py` defines the only surface the agent uses:

| Operation | Result |
|---|---|
| `check_availability(center, preference)` | list of matching slots, or `ProviderChallenge` / `ProviderUnavailable` |
| `prepare_form(session, request_payload)` | fills approved fields and stops; never activates the final control |
| `enter_code(session, code)` | types a verification code into the same request's session |

A **site map** is declarative configuration: URLs, field selectors, challenge markers, and the selector of the final control. The final control is recorded so the adapter can assert it is *never* activated.

## Stop conditions (all produce `needs_manual` + a notification)

| Condition | Error code | Retry |
|---|---|---|
| CAPTCHA, challenge, block page | `PROVIDER_CHALLENGE` | never automatic |
| Rate limit (429 or limit page) | `RATE_LIMITED` | never automatic |
| Center not in the site map | `PROVIDER_NOT_CONFIGURED` | never automatic |
| Field missing or ambiguous | `FIELD_AMBIGUOUS` | never automatic |
| Navigation timeout / crash | `PROVIDER_UNAVAILABLE` | retryable with backoff |
| Outcome uncertain (unknown state after an action) | `UNCERTAIN_OUTCOME` | never automatic |

## Manual handoff

Preparation is visible and ends before the provider's final action. The request moves to `waiting_manual`; the owner finishes in the open window and then marks the request completed or resumes monitoring.

## What must happen before live use

1. The owner approves a live test environment (separate decision).
2. The provider's permitted surface and real limits are verified and recorded here and in D-023.
3. A real site map is written and reviewed, and the stop conditions above are exercised against it.
