# VisaFG lean specification

## Scope

VisaFG is a private, local-first Windows tool for one client coordinating visa appointment requests for a family. It stores request data locally, checks a public calendar at a safe cadence, notifies the owner through Telegram, and pre-fills a visible browser form. The owner performs the final confirmation.

The first release supports requests for one to five people, either any available date or a chosen date, a shared phone number, an opt-in Android verification relay, and one Windows executable. Every automated check and acceptance test uses a local mock page.

## Non-goals

- Submitting, confirming, or paying for an appointment.
- Solving or bypassing CAPTCHA, queues, block pages, rate limits, or other provider controls.
- Fingerprint spoofing, user-agent changes/rotation, IP rotation, proxy pools, or extra sessions used to evade limits.
- Parallel active requests, iOS SMS relay, a server, Docker, a hosted database, an operator dashboard, or a backend API.
- Testing against or scraping the real provider without a separately resolved, documented authorization decision.

## User stories

- **P1 — Family data:** enter and save one to five people in a local request; reject a sixth person.
- **P1 — Monitoring:** check the calendar no more often than the configured interval, with a hard minimum of 120 seconds plus jitter; record slot sightings and send a Telegram notification for a new slot.
- **P2 — Visible fill:** when a slot appears, open a visible Playwright browser, load saved data, and stop before Confirm.
- **P2 — Sequential requests:** process requests one at a time; each request has a separate browser profile folder for data separation.
- **P3 — Android relay:** an owner-installed, owner-consented Android app relays only verification messages from the expected sender during an explicitly armed flow.
- **P3 — Windows package:** run the local workflow from one auto-starting, auto-recovering Windows `.exe`.

## Functional requirements

1. Store request and person data in SQLite on the owner’s Windows machine.
2. Support one to five people per request and any-date or chosen-date preferences.
3. Try a plain HTTP calendar request before opening a browser.
4. Enforce the 120-second minimum polling interval and add jitter.
5. Deduplicate sightings and notify only on a new slot.
6. On 403, 429, or a block page, back off exponentially and notify; do not evade the control.
7. Use a visible browser and never click or submit the final Confirm control in code.
8. Mark challenges and uncertain outcomes `needs_manual`, pause the request, and notify.
9. Keep one active request per machine and never rotate the owner’s static proxy value.
10. Keep secrets and personal data out of ordinary logs, fixtures, screenshots, and crash output.

## Components

| Component | Responsibility |
|---|---|
| Local UI | Tkinter screens for requests, status, human-needed actions, and settings. |
| SQLite store | Local request, person, settings, and sighting data. |
| Calendar monitor | Plain HTTP first, browser fallback only when needed, cadence/backoff/jitter, deduplication. |
| Telegram notifier | Redacted alerts for new slots, manual action, device state, blocks, and failures. |
| Sequential queue | One active request, request-specific profile folder, safe recovery. |
| Visible form filler | Playwright-driven visible browser; fills fields and stops before Confirm. |
| Android relay | Consent-based Android-only verification relay from the expected sender during an armed window. |
| Local mock site | Flask calendar and form used for every automated test. |
| Windows package | PyInstaller single `.exe`, auto-start, and safe auto-recovery. |

## Data model

All timestamps are stored in UTC with the owner/provider timezone stored explicitly for date preferences. Sensitive values are masked at display and never written to ordinary logs.

### `request`

- `id`: opaque local identifier.
- `label`: owner-provided request label.
- `preference_mode`: `any_available` or `chosen_date`.
- `chosen_date`: nullable date, required only for `chosen_date`.
- `timezone`: explicit IANA timezone or an unresolved owner setting.
- `phone_ref`: reference to the locally protected phone setting; never expose the raw number in logs.
- `status`: `draft`, `monitoring`, `needs_manual`, `paused`, `completed`, or `cancelled`.
- `profile_path`: request-specific browser profile directory.
- `created_at`, `updated_at`, `last_notified_at`.

### `person`

- `id`, `request_id`.
- The minimum form fields required by the approved mock/provider workflow, including name and passport fields only when confirmed.
- Sensitive fields are protected locally, masked in the UI where practical, and excluded from logs.
- A constraint limits each request to five people.

### `sighting`

- `id`, `request_id`, `seen_at`.
- `appointment_date` and a normalized slot key for deduplication.
- No OTP, password, token, raw SMS, or passport value.

### `settings`

- Poll interval, jitter bounds, notification preferences, expected SMS sender, and one owner-configured static proxy value if needed.
- Telegram credentials and other secrets are stored through the selected local secret mechanism, not in source or logs; the mechanism remains an open decision.

### Ephemeral verification state

OTP content may exist only in memory or protected short-lived handling during an explicitly armed flow. It must be discarded after processing and represented only by a redacted status/reason in durable data.
