# Testing Instructions — Planning Baseline

All current checks are documentation checks. When implementation is authorized, tests use synthetic data and a local mock provider until an approved provider test environment exists.

## Required evidence

For each task record: task ID, requirement IDs, environment, command or manual procedure, observed result, artifacts, and redaction review. Never write live credentials, personal data, SMS bodies, OTPs, passport numbers, cookies, or tokens into evidence.

## Test layers

1. Unit: validation, state machines, matching, redaction, idempotency.
2. Contract/schema: request/response validation, error codes, versioning, migration constraints.
3. Backend integration: authorization, leases, queue recovery, outbox, audit.
4. Agent integration: enrollment, heartbeat, assignment, restart, backend outage, safe stop.
5. Android relay: consent, sender/code/armed-flow filtering, offline queue, replay, revocation, redaction.
6. Session isolation: distinct request profiles, no cross-request cookies/data, cleanup and crash recovery.
7. Local end-to-end: mock availability, challenge/block, manual gate, notification deduplication, no final Confirm click.
8. Security/privacy: secret scanning, authorization boundaries, replay protection, retention/deletion behavior.
9. Packaging/release: clean Windows install, auto-start, upgrade, rollback, revoke, uninstall, and redacted support bundle.

## Required specification scenarios

- A synthetic population of 25 people, including 20 children, can be represented centrally without a five-person total cap.
- A selected population of 21 people can be previewed and split into 5+5+5+5+1 linked booking requests with no missing or duplicated membership.
- The same 21 people can also be represented as 21 independent one-person requests, or as any valid mixture of 1–5-person requests.
- Multiple independent requests can run in parallel up to a configured session limit, and each retains a separate browser-session identifier and history.
- An Android test device sends an eligible synthetic event by HTTPS POST to the Gateway/Webhook; the Windows Agent receives it through authenticated outbound HTTPS polling and applies it only to the matching Browser Session.
- A duplicate Webhook delivery is acknowledged idempotently and does not insert the code twice.
- The Windows 11 Agent works without exposing a public inbound port on the client laptop.
- No payment, checkout, invoice, wallet, or money-collection path exists in the approved product contract.

## Mandatory safety assertions

- No test contacts the real provider unless a separate approved decision and environment exist.
- No test asserts CAPTCHA bypass, rate-limit evasion, identity rotation, or automatic provider final action.
- A challenge or uncertain outcome becomes `needs_manual`.
- Duplicate delivery is idempotent.
- The provider's final action remains untouched by automation.
