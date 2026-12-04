# Implementation Plan

**Status:** Proposed; do not execute until P0 decisions D-001–D-014 are reviewed and the provider boundary is approved.  
**Planning principle:** deliver a small, working, independently verifiable slice at each stage. Use stable interfaces and avoid premature microservices.

## Proposed architecture

```text
Operator Dashboard ── HTTPS ── Backend API ── Relational DB
                                  │
                    outbound authenticated channels
                     ┌────────────┴───────────┐
             Windows Desktop Agent     Android SMS Relay
                │ per-booking session      │ enrolled device
                └── permitted/manual provider workflow ──┘
```

Backend is the source of truth for users, applicants, requests, device enrollment, verification-event routing, and audit. Dashboard calls a versioned API. Windows agent and Android relay initiate authenticated outbound connections; no inbound port forwarding is assumed. The backend queues scoped work/events and records acknowledgements. Use a relational database and one modular backend initially. Broker/queue is an implementation choice only if deployment needs justify it.

Provider adapter is a strict boundary. The MVP is manual-assist until D-001/D-002/D-014 are answered. Any permitted automation must be explicitly configured to published limits and stop on challenge, queue, rate-limit response, unsupported page, or uncertain submission. No evasion capability is designed.

## Modules and ownership

| Module | Responsibility | Owns / must not own |
|---|---|---|
| Identity & Access | users, roles, sessions, MFA policy | no provider logic |
| Applicant Registry | minimum applicant attributes and masking | no session/browser state |
| Booking Coordination | group membership, preferences, state machine | no OTP plaintext persistence |
| Provider Boundary | authorized/manual workflow adapter and pause states | no evasion or undocumented endpoints |
| Desktop Agent | health, update, work polling, local session lifecycle | no authoritative applicant database |
| Session Manager | isolated profile/process per booking, scoped health | no proxy rotation/fingerprint spoofing |
| Device Registry | enrollment, ownership, credentials, health, revocation | no SMS content in audit |
| SMS Relay & OTP Router | armed message handling, dedupe, unique routing, short-lived secret | no general inbox mirror or ambiguous routing |
| Notifications | actionable events and delivery retries | no sensitive payloads by default |
| Audit & Retention | redacted event history, export/deletion policy | never logs credentials or OTP values |
| Operator Dashboard | applicant/request/device/admin UI | respects server-side authorization |

## Suggested technology evaluation (not a committed stack)

Use a short architecture decision record before selection. Candidate defaults for a low-cost Windows-first team: a typed backend with PostgreSQL, a standard web dashboard, a Windows desktop agent packaged with a maintained installer, and a native Android client. Select exact languages/frameworks after validating team skills, free model support, security updates, Android permissions, deployment jurisdiction, and EXE distribution. Avoid libraries without active maintenance or reproducible builds. Record pinned versions and licenses.

## Data model

Canonical entities and constraints are in [`data-model.md`](data-model.md). API schemas must use opaque identifiers, UTC timestamps, explicit local timezone on date preferences, idempotency keys for retried events, and redacted views for sensitive values.

## Interfaces

Initial contract set:

- [`contracts/backend-api.yaml`](contracts/backend-api.yaml): dashboard/user-facing backend API.
- [`contracts/desktop-agent-api.yaml`](contracts/desktop-agent-api.yaml): desktop enrollment, health, scoped work, session events.
- [`contracts/sms-api.yaml`](contracts/sms-api.yaml): device enrollment and armed verification event relay.

Contracts are illustrative v1 proposals. They must be reviewed for authentication, authorization, error semantics, and data minimization before coding. Do not implement unapproved paths.

## Security and compliance workstream

1. Map data flows and legal basis/consent for applicant data and SMS relay.
2. Confirm provider terms, supported interfaces, quotas, concurrency, and manual intervention requirements.
3. Threat-model operator account compromise, lost Windows host, malicious/revoked Android device, OTP misrouting, session cross-contamination, update compromise, log leakage, and backup exposure.
4. Define MFA, role/booking ownership checks, device key rotation/revocation, TLS, database encryption, OS/managed secret storage, audit redaction, rate limits, idempotency, backup encryption, retention and deletion evidence.
5. Gate production with dependency/license review, secret scan, static analysis, API authorization tests, Android permission review, installer/update signature verification, and restore drill.

## Phased implementation roadmap

Detailed atomic tasks, dependencies, and acceptance checks are in [`tasks.md`](tasks.md). Phases are ordered so a low-capability/free coding model can work on one bounded task at a time:

0. Resolve decisions and create architecture records.
1. Initialize repo, conventions, threat model, CI skeleton and local developer setup.
2. Define schema, migrations, test database, and persistence boundary.
3. Identity, roles, audit foundation, and authorization checks.
4. Applicant and booking CRUD, validation, state machine, and operator dashboard slice.
5. Device enrollment/revocation and health reporting.
6. Android relay proof-of-concept on an owned device; no general SMS forwarding.
7. Short-lived verification event routing and ambiguity/replay safety.
8. Windows agent connectivity, local secure storage, health/recovery and installer shell.
9. Per-booking session isolation in a mock/manual workflow; provider adapter remains disabled unless approved.
10. Notifications, operational dashboard, backup/restore and retention.
11. Security, privacy, accessibility, reliability and end-to-end acceptance.
12. Signed Windows release, backend deployment, Android distribution, runbooks and rollback.

Each phase ends with a review against constitution, requirements traceability, and its acceptance criteria. No dependent phase starts on a failed gate.

## Test strategy

- Unit tests: validators, state transitions, preference timezone handling, redaction, routing decision logic, retry/idempotency.
- API integration tests: authentication, role/ownership checks, persistence/migrations, audit events, concurrency conflicts.
- Contract tests: generated OpenAPI/client compatibility and agent/relay schema validation.
- Android tests: enrollment, permission denial/revocation, offline/duplicate events, background constraints, deletion.
- Windows tests: per-user install/uninstall, startup opt-in, reconnect, one-session crash isolation, update signature/rollback, secure token storage.
- End-to-end tests with a mock provider: single/group request, unique SMS route, ambiguous route rejection, provider challenge pause, unknown submission pause. Never use a live provider for automated tests without explicit authorization.
- Security/privacy tests: log/telemetry scans for canary OTP/passport values, IDOR/role escalation, replay, revoked device, secret storage, backup restore and delete.
- Manual acceptance: operator usability, accessibility/localization, recovery instructions, consent and permissions.

## Setup and deployment plan

1. Create a private local project/repository only when separately requested; select supported Spec Kit integration and capture version.
2. Install pinned language SDKs, database/runtime, Android Studio/SDK and Windows packaging tools documented in `quickstart.md` before implementation.
3. Provide a local mock environment with synthetic data and no provider credentials.
4. Provision backend in a selected jurisdiction; configure TLS/domain, managed secrets, database encryption, backups, monitoring, retention and recovery contact.
5. Build and sign Windows installer/EXE; install per-user, enroll agent, use OS-backed secret storage, configure startup/recovery after explicit opt-in.
6. Build Android relay, publish/distribute through a reviewed channel, explain permissions and consent, enroll with one-time expiring token, and provide pause/revoke controls.
7. Pilot with synthetic data first, then limited real data after privacy/security and provider approvals; verify audit, delete and restore procedures.
8. Roll out gradually with health monitoring, rollback path, release notes and an incident/runbook process.

## Open implementation gates

P0 decisions in `research.md`; all must have an owner and answer. The recommended first deliverable after resolution is a local mock vertical slice from operator request creation through a simulated agent event, with no provider site interaction and no real SMS content.
