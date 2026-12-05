# VisaFG lean specification

## Scope

VisaFG is a private, local-first Windows tool for one client coordinating visa appointment requests for a family. It stores request data locally, reads only the public calendar page, notifies the owner through Telegram, and pre-fills a visible browser form. The owner performs the final confirmation.

The first release supports requests for one to five people, either any available date or a chosen date, one phone number per request, an opt-in Android verification relay, and one Windows executable. Every automated check and acceptance test uses a local mock page.

## Non-goals

- Submitting, confirming, or paying for an appointment.
- Solving or bypassing CAPTCHA, queues, block pages, rate limits, or other provider controls.
- Fingerprint spoofing, user-agent changes/rotation, IP rotation, proxy pools, or extra sessions used to evade limits.
- Parallel active requests, iOS SMS relay, a server, Docker, a hosted database, an operator dashboard, or a backend API.
- Logging in, using an account, submitting a form, booking, or claiming written operator authorization.

## User stories

- **P1 — Family data:** enter and save one to five people in a local request; reject a sixth person.
- **P1 — Monitoring:** read one public calendar for one city or center at a time with one HTTP request per cycle; poll every 180 seconds with plus or minus 30 seconds jitter, reject intervals below 120 seconds, record slot sightings, and send a short Arabic Telegram notification for a new slot.
- **P2 — Visible fill:** when a slot appears, open a visible Playwright browser, load saved data, and stop before Confirm.
- **P2 — Sequential requests:** process requests one at a time; each request has a separate browser profile folder for data separation.
- **P3 — Android relay:** an owner-installed, owner-consented, sideloaded Android app relays only a message from the configured sender containing a 4–8 digit code during an explicitly armed flow.
- **P3 — Windows package:** run the local workflow from one auto-starting, auto-recovering Windows `.exe`.

## Functional requirements

1. Store request and person data in SQLite on the owner’s Windows machine.
2. Support one to five people per request and any-date or chosen-date preferences.
3. Read only the public calendar page, trying a plain HTTP request before opening a browser; never log in or submit.
4. Enforce a 180-second interval with plus or minus 30 seconds jitter, reject configuration below 120 seconds, and allow one fixed User-Agent from config.
5. Deduplicate sightings and notify only on a new slot.
6. On 429, 403, CAPTCHA, or a challenge page, back off 5, 15, 30, then 60 minutes, mark the request `needs_manual`, notify, and never retry faster than the backoff.
7. Use a visible browser and never click or submit the final Confirm control in code.
8. Mark challenges and uncertain outcomes `needs_manual`, pause the request, and notify.
9. Keep one active request per machine, one city/center per cycle, and never rotate the fixed User-Agent or owner’s static proxy value.
10. Keep secrets and personal data out of ordinary logs, fixtures, screenshots, and crash output.

## Components

| Component | Responsibility |
|---|---|
| Local UI | Tkinter screens for requests, status, human-needed actions, and settings. |
| SQLite store | Local request, person, settings, and sighting data. |
| Calendar monitor | Public calendar only; one center and one HTTP request per cycle; plain HTTP first, fixed User-Agent, cadence/backoff/jitter, deduplication. |
| Telegram notifier | Short Arabic alerts from the owner’s `.env`-configured chat ID; request name, center, dates, and manual-action/failure status only. |
| Sequential queue | One active request, request-specific profile folder, safe recovery. |
| Visible form filler | Playwright-driven visible browser; fills fields and stops before Confirm. |
| Android relay | Sideloaded minSdk 26/targetSdk 34 app with `RECEIVE_SMS` only; foreground service, persistent notification, battery exemption prompt, configured sender/code filter, local queue/retry, LAN-only POST, and per-device token. |
| Local mock site | Flask calendar and form used for every automated test. |
| Windows package | PyInstaller single `.exe`, auto-start, and safe auto-recovery. |

## Data model

All timestamps are stored in UTC. Scheduling and display use Africa/Cairo. Calendar dates are taken exactly as the site shows them, with no conversion. Sensitive values are masked at display and never written to ordinary logs.

### `request`

- `id`: opaque local identifier.
- `label`: owner-provided request label.
- `preference_mode`: `any_available` or `chosen_date`.
- `chosen_date`: nullable date, required only for `chosen_date`.
- `timezone`: Africa/Cairo for scheduling and display.
- `phone_ref`: one phone number for this request, referenced through locally protected storage; never expose the raw number in logs.
- `status`: `draft`, `monitoring`, `needs_manual`, `paused`, `completed`, or `cancelled`.
- `profile_path`: request-specific browser profile directory.
- `created_at`, `updated_at`, `last_notified_at`.

### `person`

- `id`, `request_id`.
- Applicants count from 1 to 5. Each applicant has a passport number; applicants 2 to 5 also have a relationship selected from father, mother, spouse, son, brother, or sister. The request has email, mobile number, and SMS code fields.
- Form fields are located by label, never by index. Missing or ambiguous labels pause the request as `needs_manual`, notify, and never guess, skip, or submit.
- Sensitive fields are protected locally, masked in the UI where practical, and excluded from logs.
- A constraint limits each request to five people.

### `sighting`

- `id`, `request_id`, `seen_at`.
- `appointment_date` and a normalized slot key for deduplication.
- No OTP, password, token, raw SMS, or passport value.

### `settings`

- Poll interval, jitter bounds, notification preferences, expected SMS sender, and one owner-configured static proxy value if needed.
- Telegram uses only `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` from `.env`; `.env.example` lists both keys with empty values. The recipient is the owner’s own chat ID, taken once from @userinfobot at setup and not changed per request in v1.

### Ephemeral verification state

OTP content may exist only in memory or protected short-lived handling during an explicitly armed flow. It must be discarded after processing and represented only by a redacted status/reason in durable data. The Android relay accepts only `RECEIVE_SMS`, matches the configured sender, requires a 4–8 digit code, queues locally while offline, and POSTs to the Windows LAN listener using a per-device config token. Non-matching messages are ignored and never stored; one device may serve several requests only when they share that phone number.
