# VisaFG Lean Plan (start here)

This folder REPLACES the direction of the heavy platform plan in `specs/001-visa-appointment-platform/`.
Do not delete the old files. Do not build from them. Build only from this folder.

| Old (superseded) | New |
|---|---|
| Server, roles, relational DB, dashboard, audit, 100+ tasks | Single local Windows app, SQLite, 7 small phases |
| Browser sessions with provider interaction | Visible browser fill, client presses Confirm |

## Rules (never break)
1. No IP rotation, no proxy pools. One static IP.
2. No fingerprint, user-agent or browser-identity changes.
3. No CAPTCHA solving or bypass.
4. No auto-submit. The client presses the final Confirm.
5. One request at a time, one after another, from one device.
6. SMS relay: Android only, from the owner's own phone, with consent. No iPhone.
7. A separate browser profile folder per request is allowed (data separation only).

## Order of work
Read `spec.md`, then `plan.md`, then do `tasks.md` one task at a time. After each task run its test. Do not start the next task until the test passes.
