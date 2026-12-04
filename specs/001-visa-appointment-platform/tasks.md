# Implementation Tasks

**Status:** Planning queue only. Tasks are not authorization to start coding. Resolve P0 decisions and approve the phase-0 gate first.  
**Task sizing:** one task should fit a short coding-model context, change a small set of files, and have a concrete check. `[P]` means independent of other tasks in the same phase after its stated prerequisites.

## Phase 0 — Resolve scope and architecture (blocking)

- [ ] **T000** Assign an owner and answer D-001–D-014 in `research.md`; attach provider terms/official API evidence where applicable. Check: no P0 row remains OPEN or has an owner-approved safe default. (D-001…D-014)
- [ ] **T001** Confirm personal-data inventory, legal basis/consent, jurisdiction, retention, deletion, and breach contact with qualified stakeholders. Check: approved data-flow/retention decision is recorded; no live data is used before approval. (FR-015, NFR-002)
- [ ] **T002** Record technology, hosting, identity, Android distribution, Windows installer/update, language/accessibility and cost choices as short ADRs. Check: every selected option has rationale, cost, maintenance status, and rejected alternative. (NFR-004…008)
- [ ] **T003** Review provider rules and authorize permitted interaction mode/concurrency. Check: signed-off matrix names supported actions, limits, challenge behavior, and operator checkpoints; otherwise provider adapter remains manual-only. (FR-012, SC-007)
- [ ] **T004** Review and amend spec/plan/contracts/data model/tasks to reflect decisions; run a Spec Kit Analyze and requirement/security checklist. Check: all FR/SC IDs map to tasks; no critical/high unresolved gaps; constitution conflicts are zero.

## Phase 1 — Repository foundation

- [ ] **T010** Initialize the selected Spec Kit integration/runtime at the project root without overwriting authored documents; pin its version and record generated paths. Check: fresh checkout recognizes the chosen workflow and `AGENTS.md` remains authoritative.
- [ ] **T011** Create repository layout, formatter/linter conventions, ignore rules, license inventory, and synthetic-only local configuration. Check: clean checkout contains no secrets or real-person data; formatting/lint command is documented.
- [ ] **T012** Add a minimal CI pipeline for formatting, lint, unit tests, dependency/license checks and secret scanning. Check: pipeline passes on empty skeleton and fails on a seeded test secret/coding violation.
- [ ] **T013** Create a mock-provider interface and deterministic fake responses only. Check: tests can exercise success, challenge, rate-limit, maintenance, and unknown-submission states without network access. (FR-012)

## Phase 2 — Persistence and contracts

- [ ] **T020** Turn the approved logical schema into database migrations for User, Applicant, BookingRequest and BookingApplicant only. Check: migrations apply and roll back on an empty disposable database; constraints match `data-model.md`.
- [ ] **T021** Add repository/service boundaries and synthetic-data fixtures. Check: domain tests run without real provider, SMS, or cloud credentials.
- [ ] **T022** Implement request validation for group membership and preference modes/timezone. Check: unit tests cover valid 1/3/5 applicant examples, missing/duplicate members, past dates, invalid ranges, and timezone boundaries. (FR-003, FR-004)
- [ ] **T023** Validate OpenAPI YAML and generate/verify contract artifacts. Check: all three contracts parse, have consistent error/auth/idempotency conventions, and contain no undocumented provider endpoints.

## Phase 3 — Identity, authorization and audit

- [ ] **T030** Integrate selected authentication with MFA/admin recovery policy. Check: unauthenticated protected requests fail; session expiry and recovery are documented. (FR-001)
- [ ] **T031** Add server-side role and booking-ownership policy middleware. Check: table-driven tests prove operator cannot access an unassigned record by changing an identifier; admin actions are audited. (FR-001, SC-005)
- [ ] **T032** Add append-only redacted audit events for sensitive reads, writes, transitions, enrollments and revocations. Check: canary passport/OTP/token strings never appear in audit output. (FR-005, FR-010)
- [ ] **T033** Add masking/encryption boundary for approved sensitive fields using selected key management. Check: database/API default view is masked; access to unmasked values is explicit, authorized and audited. (NFR-001, NFR-002)

## Phase 4 — Applicant and booking vertical slice

- [ ] **T040** Implement applicant create/list/read/update/archive with validation. Check: duplicate warning, masking, role scope, and audit acceptance cases pass. (US-1, FR-002)
- [ ] **T041** Implement request create/read/update with applicants and preference. Check: requests for individual and groups preserve membership and reject invalid input; no session or provider calls occur. (US-2, US-3)
- [ ] **T042** Implement request state machine and optimistic concurrency. Check: allowed transitions pass; invalid transitions and stale versions return conflict; every transition is atomic with audit. (FR-005)
- [ ] **T043** Build minimal operator dashboard for applicant/request search, detail, and next action. Check: an operator can finish the mock workflow without CLI; authorization is enforced by API, not just hidden UI. (US-7)
- [ ] **T044** Add export, archive, deletion and retention-policy behavior after T001 approval. Check: deletion request is traceable, backups/retention behavior is documented, and audit keeps only approved redacted evidence. (FR-015)

## Phase 5 — Device registry and relay proof of concept

- [ ] **T050** Add device enrollment challenges, ownership binding, credential rotation, pause and revocation. Check: single-use/expiry/replay tests pass and revoked device requests fail immediately. (FR-008)
- [ ] **T051** Add health/last-seen events for devices. Check: offline/stale state derives from documented threshold and does not contain message content. (US-7)
- [ ] **T052** Validate Android version, SMS permission and distribution constraints using a test-only app on an owned device. Check: permissions/consent and background behavior are documented; no broad relay is enabled. (D-007, D-008)
- [ ] **T053** Build opt-in Android enrollment, pause, revoke and health UI. Check: permission denial and revocation visibly disable relay; no message is collected outside explicit armed window. (US-6)
- [ ] **T054** Add local fake-SMS test harness and relay protocol client. Check: duplicate, late, offline, malformed and revoked-device cases are reproducible with synthetic messages. (FR-009)

## Phase 6 — Verification routing

- [ ] **T060** Implement explicit operator-armed VerificationWindow with request/device/phone binding and expiry. Check: same phone linked to multiple requests cannot select a target by phone number alone. (D-006)
- [ ] **T061** Implement idempotent event intake and unique routing; process content in memory/short-lived protected storage only. Check: zero or multiple eligible windows are rejected; exactly one window receives event; duplicate is no-op. (FR-009, SC-003)
- [ ] **T062** Add OTP redaction and short expiry/deletion behavior across logs, crash reports and telemetry. Check: canary OTP is absent after each processing path and retention boundary. (FR-010, SC-004)
- [ ] **T063** Add operator resolution screen for rejected/ambiguous events that does not expose content by default. Check: resolution requires authenticated action, is audited, and cannot re-route an expired/revoked event. (US-6)

## Phase 7 — Windows agent and independent sessions

- [ ] **T070** Implement Windows agent enrollment, secure token storage, outbound connection and health heartbeat. Check: no inbound firewall port is needed; token is absent from files/logs; revoked token reconnect fails. (FR-007)
- [ ] **T071** Add agent UI for status, cloud connection, Start/Stop, startup opt-in and recent redacted logs. Check: core operation requires no command line and startup is user-controlled. (US-5)
- [ ] **T072** Implement one-session-per-request lifecycle with isolated local profile and scoped state. Check: two synthetic requests have separate cookies/files/process ownership; stopping/crashing A leaves B healthy. (FR-006, SC-001, SC-002)
- [ ] **T073** Implement pause-for-human/unknown-submission states and safe recovery. Check: mock challenge or uncertain result halts; no blind retry or hidden submission occurs. (FR-012)
- [ ] **T074** Add crash recovery, bounded retries, backoff and health diagnostics. Check: repeated backend/network failure does not create duplicate work; operator sees an actionable error. (NFR-003, NFR-004)

## Phase 8 — Provider boundary (conditional)

- [ ] **T080** Implement only the provider-approved adapter documented by T003; default configuration remains disabled. Check: adapter refuses to start if authorization/version/limits are absent.
- [ ] **T081** Add provider contract tests with mocks for only approved operations. Check: challenges, quota responses and uncertain submission always pause for a human; no live-site tests without separate authorization.
- [ ] **T082** Add operator-confirmation and final review step for any consequential provider submission. Check: submission cannot occur without an authenticated confirmation and a visible request summary.

## Phase 9 — Notifications and operations

- [ ] **T090** Add in-app notifications for human action, device offline, agent offline and failures. Check: deduplication/retry is idempotent and payloads are redacted. (US-8)
- [ ] **T091** Add operational dashboard for agent/device health and redacted audit search. Check: scoped roles see only permitted requests; sensitive values are not searchable. (US-7)
- [ ] **T092** Configure encrypted backups, restore procedure, monitoring and alerts. Check: restore drill meets an owner-approved recovery objective and retention rules.
- [ ] **T093** Add data export/deletion verification and retention job. Check: synthetic records expire on schedule and deletion evidence is available without retaining unnecessary PII. (FR-015)

## Phase 10 — Release readiness and deployment

- [ ] **T100** Perform threat-model review and security/privacy checklist; remediate critical/high findings. Check: no open critical/high finding, with evidence linked. (NFR-001, NFR-002, SC-005)
- [ ] **T101** Run cross-platform integration suite using mock provider and synthetic data. Check: SC-001…SC-006 pass and test artifacts are redacted.
- [ ] **T102** Package Windows installer/EXE, code-sign/verify, test update and rollback, and document uninstall/data cleanup. Check: clean Windows 10/11 machine completes install, startup, reconnect, update, rollback and uninstall.
- [ ] **T103** Deploy backend to selected jurisdiction/environment with TLS, secrets, backup, monitoring, retention and rollback. Check: deployment smoke and restore drills pass; recurring costs documented.
- [ ] **T104** Distribute Android app through approved channel; verify consent, enrollment, permission revocation and update rollback. Check: relay can be paused/revoked and no SMS content leaves outside armed flow.
- [ ] **T105** Complete operator runbook, incident response, release checklist, support path and acceptance sign-off. Check: an operator can follow recovery steps without developer access.

## Traceability map

| Requirement/story | Primary tasks |
|---|---|
| FR-001, SC-005 | T030–T033, T100 |
| FR-002, US-1 | T020–T022, T040 |
| FR-003, US-2 | T022, T041 |
| FR-004, US-3 | T022, T041 |
| FR-005 | T032, T042 |
| FR-006, FR-007, US-5, SC-001, SC-002 | T070–T074, T101, T102 |
| FR-008, US-6 | T050–T054 |
| FR-009, SC-003 | T060–T063 |
| FR-010, SC-004 | T032, T062, T100, T101 |
| FR-011, US-7 | T043, T051, T091 |
| FR-012 | T013, T073, T080–T082 |
| FR-013, SC-006 | T071, T102 |
| FR-014 | T023, T070, T054 |
| FR-015 | T001, T044, T093, T103 |
| US-8 | T090 |
| SC-007 | T003, T080, T100 |
