# VisaFG lean plan

## Architecture

```text
Windows .exe
├── Tkinter local UI
├── SQLite file
├── Calendar monitor ── plain HTTP first ── local/mock provider response
├── Sequential request queue
├── Playwright visible browser ── separate profile per request
├── Telegram notifier
└── Android relay input (owner-installed and consented only)
```

There is no server, Docker deployment, backend, or remote database. The Windows executable is the owner’s control point and source of truth. A local Flask mock site supplies deterministic calendar and form behavior for tests. Real-provider form interaction and booking are out of scope; the monitor reads only the public calendar page.

The monitor reads only the public calendar page. It handles one city or center at a time and sends one HTTP request per cycle. It never logs in, uses an account, submits a form, books, or claims written operator authorization. A configured fixed User-Agent is used without rotation. If the operator asks the system to stop, it stops.

## Technology choices

- Python 3.11+ for the Windows application and tests.
- Playwright with a visible Chromium browser for form filling only.
- Tkinter for the small local UI.
- SQLite for local persistence.
- Flask for the local mock calendar/form site only.
- Kotlin for the Android-only SMS relay.
- Telegram Bot API for redacted alerts.
- PyInstaller for the single Windows `.exe`.

Telegram configuration is `.env`-only: `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`. `.env.example` contains those keys with empty values. The owner’s own chat ID is taken once from @userinfobot at setup. Messages are short Arabic text containing only request name, center, and dates found; no names, passport numbers, or codes.

The Android relay is minSdk 26/targetSdk 34 and distributed as a sideloaded APK, never through the Play Store. It requests `RECEIVE_SMS` only, runs a foreground service with a persistent notification, prompts for battery-optimization exemption, filters by configured sender and a 4–8 digit code, queues/retries locally while offline, and POSTs with a per-device config token to a listener bound only to the LAN interface. One phone number belongs to each request; one device may serve several requests only when they share that number.

Scheduling and display use Africa/Cairo; stored timestamps use UTC. Calendar dates are copied exactly as displayed by the site. Form fields are found by label, never index: applicant count 1–5, passport number per applicant, relationship for applicants 2–5 from father/mother/spouse/son/brother/sister, email, mobile number, and SMS code. A missing or ambiguous label pauses as `needs_manual`, notifies, and never guesses, skips, or submits.

These are the supplied defaults, not permission to add services or dependencies beyond the plan. Any change requires a written decision first.

## Safety and control flow

1. The owner creates or edits a local request.
2. The monitor rejects configuration below 120 seconds, waits 180 seconds plus or minus 30 seconds jitter, reads one public calendar for one city or center, sends exactly one HTTP request, and deduplicates sightings.
3. A new matching slot produces a Telegram notification; it does not reserve or submit anything.
4. The sequential queue selects at most one request and opens its isolated profile.
5. Playwright fills the visible form and stops before Confirm.
6. The owner reviews the visible form and presses Confirm manually if they choose.
7. CAPTCHA, a challenge page, block page, 403, or 429 pauses the request as `needs_manual`, notifies, and backs off for 5, 15, 30, then 60 minutes. It never retries faster than the backoff. An uncertain result or missing/ambiguous form label also pauses and notifies.

The optional static proxy setting is one owner-configured value only. It is never rotated and is not a mechanism for bypassing provider limits. The fixed User-Agent is likewise never rotated. If the operator asks the system to stop, it stops.

## Build order

Build the seven phases in [`tasks.md`](tasks.md), in order. Each phase is one small slice with a local mock acceptance test. Do not begin the next phase after a failed acceptance test. No real provider credentials, real personal data, or live-site tests are needed for any phase.

## Local quality bar

- Tests are deterministic and use the Flask mock site and synthetic records.
- Logs and test artifacts are scanned for canary OTPs, tokens, passwords, passport numbers, and raw SMS.
- The queue test proves no overlap and distinct profile paths.
- The form-fill test proves Confirm is still available and was not clicked by code.
- Packaging is verified on a clean Windows machine before release claims are made.
- The repository and any produced package remain private.
