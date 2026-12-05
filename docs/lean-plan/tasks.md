# VisaFG lean tasks

Work one task at a time. Every task is small enough to finish and test in one go. Tests use only the local Flask mock site and synthetic data. Do not start a later task when the current acceptance test fails.

## Phase 0 — Local mock site

- [ ] **T0.1** Create the Flask mock calendar with a deterministic hidden/visible slot toggle.
- [ ] **T0.2** Add the mock form with synthetic family fields and a visible Confirm button; record whether it was clicked.

Acceptance test against the local mock page: toggle a slot and observe it on the mock calendar; load the form and verify the Confirm button is present and untouched.

## Phase 1 — Family data

- [ ] **T1.1** Create SQLite tables for `request` and `person` with the five-person limit.
- [ ] **T1.2** Add the Tkinter form to create, edit, and reload a request with any-date or chosen-date preference.
- [ ] **T1.3** Add masking/redaction helpers and synthetic-only fixtures; never log sensitive fields.

Acceptance test using the local mock page as the test fixture: save five synthetic people, reject the sixth, restart the app, and verify the five records and preference survive without sensitive values in logs.

## Phase 2 — Calendar monitor and notification

- [ ] **T2.1** Read one public calendar page with exactly one HTTP request per cycle; do not log in or use a browser fallback for monitoring.
- [ ] **T2.2** Enforce a 180-second interval with plus or minus 30 seconds jitter, reject configuration below 120 seconds, and use one fixed configured User-Agent.
- [ ] **T2.3** Deduplicate slots in `sighting` and send a redacted Telegram alert only for a new matching slot.
- [ ] **T2.4** Add 403/429/CAPTCHA/challenge backoff at 5, 15, 30, then 60 minutes, mark `needs_manual`, and notify without retrying faster than the backoff.

Acceptance test against the local mock page: reveal a mock slot, run two checks, and observe exactly one sighting and one alert; simulate 403, 429, and a block page and observe backoff plus notification without any evasion behavior.

## Phase 3 — Sequential queue and profile isolation

- [ ] **T3.1** Add a queue that permits one active request per machine.
- [ ] **T3.2** Create a separate browser profile folder for each request.
- [ ] **T3.3** Keep proxy configuration absent by default and permit at most one owner-configured static value, never rotation.

Acceptance test against the local mock page: run two synthetic requests and observe strict order, no overlap, distinct profile folders, and no rotation or extra session.

## Phase 4 — Visible form fill

- [ ] **T4.1** Open a visible Playwright browser using the selected request profile.
- [ ] **T4.2** Fill the mock form from SQLite and stop before Confirm.
- [ ] **T4.3** Pause as `needs_manual` and notify on CAPTCHA, block, unsupported page, or uncertain outcome.

Acceptance test against the local mock page: verify the mock form contains the correct synthetic family data, the browser is visible, Confirm remains unclicked, and challenge/uncertain simulations pause and notify.

## Phase 5 — Android SMS relay

- [ ] **T5.1** Build the owner-consented, sideloaded Android relay for minSdk 26/targetSdk 34 with `RECEIVE_SMS` only, foreground notification, and battery-exemption prompt.
- [ ] **T5.2** Accept only a configured sender containing a 4–8 digit code; ignore and never store other messages.
- [ ] **T5.3** POST through the LAN-only listener with a per-device config token, queue locally while offline, and discard the OTP after redacted processing.

Acceptance test against the local mock page’s relay-status view: send a fake expected-sender code from an owned Android test device and observe a redacted laptop notification; verify wrong sender, no consent, paused, revoked, and unarmed cases are rejected without retained OTP content.

## Phase 6 — Windows executable

- [ ] **T6.1** Package the local app as one PyInstaller `.exe` with SQLite and required browser assets documented.
- [ ] **T6.2** Add auto-start on boot and safe auto-recovery without duplicate active requests.
- [ ] **T6.3** Verify private distribution, secret handling, and clean-machine setup instructions.

Acceptance test against the local mock page: on a clean Windows 10/11 machine, launch the `.exe`, restart it, and verify phases 1–4 work against the mock, auto-recovery does not duplicate work, and no secrets appear in files or logs.
