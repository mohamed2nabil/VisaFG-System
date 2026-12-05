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

There is no server, Docker deployment, backend, or remote database. The Windows executable is the owner’s control point and source of truth. A local Flask mock site supplies deterministic calendar and form behavior for tests. The real provider boundary remains manual and disabled until the open authorization decision is resolved.

## Technology choices

- Python 3.11+ for the Windows application and tests.
- Playwright with a visible Chromium browser for form filling only.
- Tkinter for the small local UI.
- SQLite for local persistence.
- Flask for the local mock calendar/form site only.
- Kotlin for the Android-only SMS relay.
- Telegram Bot API for redacted alerts.
- PyInstaller for the single Windows `.exe`.

These are the supplied defaults, not permission to add services or dependencies beyond the plan. Any change requires a written decision first.

## Safety and control flow

1. The owner creates or edits a local request.
2. The monitor waits at least 120 seconds plus jitter, tries a plain HTTP calendar request, and deduplicates sightings.
3. A new matching slot produces a Telegram notification; it does not reserve or submit anything.
4. The sequential queue selects at most one request and opens its isolated profile.
5. Playwright fills the visible form and stops before Confirm.
6. The owner reviews the visible form and presses Confirm manually if they choose.
7. CAPTCHA, a block page, 403, 429, an uncertain result, or an unsupported flow pauses the request as `needs_manual`, applies backoff where applicable, and sends a redacted notification.

The optional static proxy setting is one owner-configured value only. It is never rotated and is not a mechanism for bypassing provider limits.

## Build order

Build the seven phases in [`tasks.md`](tasks.md), in order. Each phase is one small slice with a local mock acceptance test. Do not begin the next phase after a failed acceptance test. No real provider credentials, real personal data, or live-site tests are needed for any phase.

## Local quality bar

- Tests are deterministic and use the Flask mock site and synthetic records.
- Logs and test artifacts are scanned for canary OTPs, tokens, passwords, passport numbers, and raw SMS.
- The queue test proves no overlap and distinct profile paths.
- The form-fill test proves Confirm is still available and was not clicked by code.
- Packaging is verified on a clean Windows machine before release claims are made.
- The repository and any produced package remain private.
