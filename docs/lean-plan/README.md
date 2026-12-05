# VisaFG lean plan

This folder is the current planning baseline for VisaFG. It supersedes the earlier enterprise platform plan. The source `.txt` files are preserved under `specs/` as authored input; these Markdown files are the working copies for review and, only after explicit approval, implementation.

## Superseded plans

| Plan | Status | Reason |
|---|---|---|
| [`specs/001-visa-appointment-platform/`](../../specs/001-visa-appointment-platform/) | Superseded | Enterprise backend, database, operator roles, relay service, and large task queue are not the selected direction. |
| [`specs/visafg-README.txt`](../../specs/visafg-README.txt), [`visafg-spec.txt`](../../specs/visafg-spec.txt), [`visafg-plan.txt`](../../specs/visafg-plan.txt), [`visafg-tasks.txt`](../../specs/visafg-tasks.txt) | Preserved source | Plain-text source for this lean conversion; do not delete or edit as a side effect of implementation. |
| This folder | Current | Lean, local-first plan with seven independently testable phases. |

## Reading order

Read [`AGENTS.md`](AGENTS.md), then [`spec.md`](spec.md), [`plan.md`](plan.md), and [`tasks.md`](tasks.md). Work on one task at a time and do not start the next task until its local mock acceptance test passes.

## Hard rules

- Notify only. Never submit, confirm, or pay for an appointment. The human presses the final Confirm button.
- Never solve or bypass CAPTCHA. On a challenge, pause the request, mark it `needs_manual`, and notify the owner.
- Never spoof fingerprints, rotate user agents, rotate IPs, use proxy pools, or add sessions to evade limits. Use one fixed User-Agent string from config. One static proxy value configured by the owner is allowed and is never rotated.
- Allow only one active request at a time from one machine.
- Read only the public calendar page: no login, account, form submission, or booking. Monitor one city or center at a time with one HTTP request per cycle.
- Poll every 180 seconds with plus or minus 30 seconds jitter. Reject configuration below the hard minimum of 120 seconds. On HTTP 429, HTTP 403, CAPTCHA, or a challenge page, back off for 5, 15, 30, then 60 minutes, mark the request `needs_manual`, and notify. Never retry faster than the backoff.
- Relay SMS only from Android phones whose owner installed the app and consented, and only verification messages from the expected sender. There is no iOS app.
- Never log secrets: OTP codes, passwords, tokens, passport numbers, cookies, or raw SMS bodies. Mask sensitive values.
- Ship the local Windows desktop app as one `.exe`, using SQLite, with no server and no Docker. It auto-starts on boot and auto-recovers safely.
- Keep the repository private.
- Test only against a local mock page. Never test against the real appointment provider.

## Resolved decisions

The resolved decisions are recorded verbatim in [`decisions.md`](decisions.md) and are binding on the lean plan.
