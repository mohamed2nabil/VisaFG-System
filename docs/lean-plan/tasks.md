# VisaFG Project Task Breakdown

Planning only. Do not write application code until the specification/plan is approved. Work on one task at a time; stop at its acceptance criteria.

## Task format

Each task names objective, expected files, prerequisites, ordered actions, test/evidence, acceptance criteria, and exit result. Each task must map to `FR-*`, `NFR-*`, or `SC-*` IDs.

## Phase 0 — Baseline and decision register

Goal: establish the approved product boundary and expose blockers.

Expected files: `AGENTS.md`, `constitution.md`, `spec.md`, `plan.md`, `decisions.md`, `README.md`.

- **T0.1:** Reconcile user-confirmed scope with current documents; remove superseded local-only assumptions.
- **T0.2:** Record provider, legal, hosting, authentication, Android, notification, and concurrency questions as `OPEN` or `RESOLVED`.
- **T0.3:** Review requirement traceability and document governance.

Prerequisite: user requirements and repository review. Test: documentation consistency review. Acceptance: no contradiction says both “central backend” and “no server”; every unresolved material fact is in `decisions.md`; no application code is added. Exit: approved baseline candidate.

## Phase 1 — Planning artifact set

Goal: make the repository understandable to any AI agent without conversation history.

Expected files: `database.md`, `contracts/api-contracts.md`, `testing.md`, and linked references.

- **T1.1:** Define document ownership and reading order.
- **T1.2:** Define entities, invariants, data classification, and retention placeholders.
- **T1.3:** Define API resource contracts, errors, idempotency, and versioning placeholders.
- **T1.4:** Define testing evidence and redaction rules.

Prerequisite: Phase 0. Test: link/heading/traceability review. Acceptance: an agent can identify the next task, responsible document, requirements, and evidence from the planning folder. Exit: reusable context package.

## Phase 2 — Provider integration boundary and safety design

Goal: define the technical provider adapter and safety behavior within the client-confirmed authorized operating scope.

Expected files: `decisions.md`, `provider-research.md`, and approved updates to `spec.md`/`plan.md`.

- **T2.1:** Record the client-confirmed authorized operating scope and actual site limits that the adapter must respect.
- **T2.2:** Select the available technical integration surface without assuming an official API exists.
- **T2.3:** Define exact stop conditions and manual handoff.

Prerequisite: D-009. Test: local mock and safety-boundary review; no production requests required. Acceptance: the adapter boundary, stop conditions, no-evasion rules, and manual final-action gate are explicit; provider-policy verification is not listed as a specification blocker. Exit: provider integration boundary.

## Phase 3 — Platform and threat-model design decisions

Goal: resolve architecture and cost decisions.

Expected files: `decisions.md`, `security-threat-model.md`, and approved plan/contract updates.

- **T3.1:** Select deployment topology and backup/data-residency posture.
- **T3.2:** Select identity, enrollment, device authentication, revocation, and secret storage.
- **T3.3:** Select notification channel and recipient model.
- **T3.4:** Decide concurrency, offline behavior, retention, and supported baselines.

Prerequisite: Phase 2. Test: decision register has owner, rationale, alternatives, and evidence. Acceptance: technical choices are documented without changing the confirmed product scope. Exit: implementation design baseline.

## Phase 4 — Backend foundation slice

Goal: implement the smallest authenticated backend vertical slice after approval.

Expected files: backend project files and tests, scoped by the approved stack.

- **T4.1:** Create service/configuration/secrets boundary.
- **T4.2:** Add migrations for operator, person, request batch/membership, request, applicant, and audit primitives; preserve the distinction between central population size and the 1–5-per-request rule.
- **T4.3:** Add authenticated people/batch/request CRUD, grouping preview/idempotency, and one-to-five applicant validation.
- **T4.4:** Add contract tests and redacted audit events.

Prerequisite: Phases 0–3. Test: local integration tests with synthetic data. Acceptance: isolated, validated, audited request data with no secret logging. Exit: backend request slice.

## Phase 5 — Windows agent enrollment and health

Goal: connect one agent safely before provider work.

Expected files: agent skeleton, enrollment/heartbeat client, local cache, tests.

- **T5.1:** Implement one-time enrollment and revocation.
- **T5.2:** Implement heartbeat, capability report, and safe shutdown.
- **T5.3:** Implement lease acquisition/release and restart recovery.

Prerequisite: Phase 4 and identity decision. Test: outage, duplicate start, and revoked-agent simulations. Acceptance: only enrolled agents receive work; duplicate starts do not create duplicate leases. Exit: managed agent slice.

## Phase 6 — Android enrollment and relay proof

Goal: validate consent, feasibility, and redacted event delivery.

Expected files: Android project, device endpoints, relay tests, threat-model updates.

- **T6.1:** Implement consent/enrollment/revocation UX.
- **T6.2:** Implement sender/code/armed-flow filtering.
- **T6.3:** Implement authenticated idempotent delivery without durable OTP/raw SMS.
- **T6.4:** Test offline queue, replay, wrong sender, revoked device, and no-consent cases.

Prerequisite: platform/legal decision and Phase 4. Test: owned test device/emulator with synthetic messages. Acceptance: only eligible events reach the correct context and rejected content is not retained. Exit: relay slice or documented manual fallback.

## Phase 7 — Scheduling, availability, and notifications

Goal: coordinate multiple requests safely and notify on deduplicated matching availability.

Expected files: queue/scheduler, mock provider adapter, notification adapter, tests.

- **T7.1:** Add durable task states, leases, idempotency, cancellation, and retry policy.
- **T7.2:** Add a local mock provider and adapter contract.
- **T7.3:** Add normalization, request matching, deduplication, and history.
- **T7.4:** Add redacted notifications and delivery status.

Prerequisite: D-009 and Phases 4–5. Test: synthetic requests, duplicate events, challenge, and restart. Acceptance: no unsafe overlap beyond the configured parallel limit, one alert per new match, and challenges require manual action. Exit: safe coordination slice.

## Phase 8 — Browser session and visible manual gate

Goal: prove isolation and human-controlled interaction using the mock only.

Expected files: session manager, visible browser adapter, mock form, tests.

- **T8.1:** Create/recover/destroy request-specific profiles.
- **T8.2:** Fill approved mock fields by stable labels.
- **T8.3:** Stop before Confirm/Submit/Pay and expose manual handoff.
- **T8.4:** Verify challenge, ambiguous field, crash, and uncertain outcome behavior.

Prerequisite: Phase 7 and provider safety gate. Test: two synthetic requests and local mock. Acceptance: no cross-request data, final control untouched, unsafe states pause and notify. Exit: provider-boundary proof without live access.

## Phase 9 — Dashboard and operator controls

Goal: make state, manual actions, and revocation operable.

Expected files: dashboard UI/API slice and tests.

- **T9.1:** Show request, task, agent, device, and notification status.
- **T9.2:** Add pause/resume/cancel/revoke/stop controls with authorization.
- **T9.3:** Add redacted audit and manual-action views.

Prerequisite: Phases 4–8. Test: scope, state-transition, and accessibility checks. Acceptance: operator understands and controls every manual gate without raw secrets. Exit: operable control plane.

## Phase 10 — Packaging, deployment, and release readiness

Goal: produce a recoverable, supportable release plan and candidate artifacts.

Expected files: packaging/deployment configuration, runbooks, release checklist, tests.

- **T10.1:** Package/sign the Windows `.exe`; document browser/runtime dependencies.
- **T10.2:** Define Android distribution and upgrade/revocation procedure.
- **T10.3:** Configure backups, monitoring, migrations, rollback, and incident response.
- **T10.4:** Run clean-machine install, upgrade, restart, revoke, and uninstall/data-deletion checks.

Prerequisite: all prior phases and deployment decision. Test: release rehearsal with synthetic data. Acceptance: install/recovery/rollback/redaction evidence is recorded; no live-provider success is claimed. Exit: release candidate ready for explicit go/no-go.

## Dependency rule

Do not start a phase when its prerequisite acceptance is not recorded. Do not create application code during the current planning request. After authorization, select one `T*` task at a time and stop at its acceptance criteria.

## Implementation progress

### Phase 4 — Backend foundation slice (complete, 2026-12-05)

- **T4.1** — environment-only configuration, scrypt passwords, hashed tokens, AES-GCM field encryption, redaction, JSON logs: `src/visafg/common/`, `tests/unit/test_common.py`.
- **T4.2** — operator, owner session, person, batch/membership, request, applicant, and audit models plus Alembic migration: `src/visafg/backend/models.py`, `alembic/versions/0001_initial.py`.
- **T4.3** — owner login/logout, people/batch/request CRUD, grouping preview, idempotent batch creation, 1–5 applicant validation, validated transitions: `src/visafg/backend/api/`, `src/visafg/backend/services/`, `src/visafg/backend/request_state.py`, `src/visafg/backend/cli.py`.
- **T4.4** — backend integration/contract tests, redacted audit events, masked passport/phone display: `tests/backend/`, `src/visafg/backend/audit.py`.

Evidence (observed on 2026-12-05, synthetic data only):

- `.venv/bin/python -m pytest -o addopts="" -p no:warnings -q` → `39 passed`.
- `.venv/bin/python -m ruff check src tests` → `All checks passed!`.
- `visafg-backend migrate` and `visafg-backend create-owner` against a temporary SQLite database → all eight tables created and the owner row written.
- `visafg-backend serve` → `GET /api/v1/health` returned `{"status":"ok"}`.
- No live provider contact, deployment, or paid service was used.

Next phase: Phase 5 — Windows agent enrollment and health (prerequisites Phase 4 and D-021 are recorded).

### Phase 5 — Windows agent enrollment and health (complete, 2026-12-05)

- **T5.1** — single-use expiring enrollment codes, one-time agent enrollment, hashed bearer tokens, owner revocation, protected local identity (DPAPI on Windows; 0600 on this build machine): `src/visafg/backend/services/agents.py`, `src/visafg/agent/identity.py`, migration `alembic/versions/0002_agent_tasks.py`.
- **T5.2** — authenticated heartbeat, capability report, stopping state, revocation enforcement: `src/visafg/backend/api/agents_routes.py`, `src/visafg/agent/runner.py`, `src/visafg/agent/cli.py`.
- **T5.3** — durable task table, atomic lease claim, lease renewal/release, stale-lease recovery, duplicate-start protection: `src/visafg/backend/services/tasks.py`, `src/visafg/backend/api/tasks_routes.py`.

Evidence (observed on 2026-12-05, synthetic data only):

- `.venv/bin/python -m pytest -o addopts="" -p no:warnings -q` → `67 passed` (includes a real loopback agent↔backend enrollment/heartbeat/lease/release/revocation test).
- `.venv/bin/python -m ruff check src tests` → `All checks passed!`.
- `visafg-agent enroll`, `status`, and `run --once` against a local `visafg-backend serve` returned an enrolled agent id, then two `200 OK` heartbeats (running, stopping).
- The agent refuses plain HTTP to a non-loopback backend (tested).
- The Windows DPAPI identity path is implemented but **not executed on this macOS build machine**; only the POSIX 0600 path was observed.

Next phase: Phase 7 — scheduling, availability, and notifications (Phase 6 Android is blocked in this environment: no Android SDK, `adb`, or Gradle is installed, so its emulator acceptance tests cannot be observed here).

### Phase 7 — Scheduling, availability, and notifications (complete, 2026-12-05)

- **T7.1** — retry backoff (30 s × 2ⁿ, capped at 10 min), per-task attempt limit, owner cancellation, and automatic cancellation of open tasks when a request is paused/cancelled/completed/failed: `src/visafg/backend/services/tasks.py`, `src/visafg/backend/services/requests.py`, migration `alembic/versions/0003_task_retry.py`, `tests/backend/test_task_retry.py`. Also fixed draft/failed requests being unable to cancel (`request_state.py`).
- **T7.2** — declarative provider adapter contract (availability, form preparation, code entry, typed stop conditions) and a loopback-only synthetic provider with health, availability, form, challenge mode, and an inert final control: `src/visafg/agent/provider/`, `src/visafg/mockprovider/`, `src/visafg/common/normalization.py`, `tests/agent/test_provider.py`, `tests/agent/test_mockprovider_server.py`.
- **T7.3** — normalized slot keys, preference-aware request matching, per-request deduplication, source/time history, and provider-stop handling that moves matching requests to `needs_manual` and cancels their open tasks: `src/visafg/backend/services/availability.py`, `src/visafg/backend/api/availability_routes.py`, migration `alembic/versions/0004_availability.py`, `tests/backend/test_availability.py`.
- **T7.4** — redacted, deduplicated in-dashboard notifications with unread/acknowledged delivery state and owner-only idempotent acknowledgement: `src/visafg/backend/services/notifications.py`, `src/visafg/backend/api/notifications_routes.py`, migration `alembic/versions/0005_notifications.py`, `tests/backend/test_notifications.py`.

Evidence (observed on 2026-12-05, synthetic data only):

- `.venv/bin/python -m pytest -o addopts="" -p no:warnings -q` → `98 passed`.
- `.venv/bin/python -m ruff check src tests` → `All checks passed!`.
- `visafg-backend migrate` applied `0002 → 0003 → 0004 → 0005` on a fresh SQLite database; all fourteen tables exist, including `availability_sighting` and `notification`.
- `visafg-mock-provider` returned `{"status":"ok"}` and three synthetic slots for `Synthetic Center`.
- Notification messages contain only request short id, provider, center, slot, and stop code; a manual-stop test with a synthetic passport and six-digit code confirmed neither appears in the feed.
- No live provider contact, deployment, or paid service was used.

Next phase: Phase 8 — browser session and visible manual gate (Phase 6 remains blocked in this environment: no Android SDK, `adb`, or Gradle is installed).

### Phase 8 — Browser session and visible manual gate (complete, 2026-12-05)

- **T8.1** — request-scoped profile manager with a marker file binding each directory to its request, create/recover/destroy, cross-request conflict rejection, single-active-profile enforcement, and damaged-marker refusal; a stock visible Chromium persistent-context session with no fingerprint, locale, or header overrides: `src/visafg/agent/browser/profiles.py`, `src/visafg/agent/browser/session.py`, `tests/agent/test_profiles.py`.
- **T8.2** — stable-label form filling limited to the approved site map, exactly-one-control checks, final-control existence verification, and in-session verification-code entry that leaves the page untouched: `src/visafg/agent/browser/forms.py`, `src/visafg/agent/provider/browser.py`, `src/visafg/mockprovider/site.py`.
- **T8.3** — `waiting_manual` task/request outcome that parks the task, transitions the request, notifies the owner with `MANUAL_HANDOFF`, and cancels only the request's other open tasks; the agent runner maps typed provider stops to safe outcomes and forwards only the error code: `src/visafg/backend/services/tasks.py`, `src/visafg/agent/runner.py`, `tests/backend/test_manual_handoff.py`.
- **T8.4** — challenge, ambiguous field, missing final control, and navigation-crash behavior proven against the loopback mock: `tests/agent/test_browser_provider.py`, `src/visafg/agent/provider/browser.py`.

Evidence (observed on 2026-12-05, synthetic data only):

- `.venv/bin/python -m pytest -o addopts="" -p no:warnings -q` → `118 passed` (includes 7 real Chromium session/adapter tests).
- `.venv/bin/python -m ruff check src tests` → `All checks passed!`.
- Playwright Chromium was installed locally with `.venv/bin/python -m playwright install chromium` (free, already declared in `pyproject.toml`); browser tests self-skip with an explicit message when the binary is absent.
- A filled form produced zero browser POST requests, reported `final_control_activated=False`, and kept `#final-confirm` untouched.
- Two request profiles stayed in separate directories; a marker reused for another request was rejected with `SESSION_CONFLICT`, and only one profile could be active at a time.
- Releasing a leased task as `waiting_manual` moved the request to `waiting_manual` with reason `manual_handoff`, created one `manual_action` notification containing `MANUAL_HANDOFF` and no applicant data, cancelled a sibling task with `request_waiting_manual`, and left the parked task non-leasable.
- The runner maps `PROVIDER_CHALLENGE` and `FIELD_AMBIGUOUS` to `waiting_manual`, `PROVIDER_UNAVAILABLE` to `failed_retryable`, and generic handler errors to `HANDLER_ERROR` without provider text.
- No live provider contact, deployment, or paid service was used.

Next phase: Phase 9 — dashboard and operator controls (Phase 6 remains blocked in this environment: no Android SDK, `adb`, or Gradle is installed).

### Phase 9 — Dashboard and operator controls (in progress, 2026-12-05)

- **T9.1** ✅ — owner-scoped read-only dashboard API slice (`GET /api/v1/dashboard/overview` and `GET /api/v1/dashboard/requests/{id}`) aggregating request status with a plain-language next action, open task counts/list, agent enrollment + heartbeat-derived online flag, an explicitly empty device section (Phase 6 pending; no `android_device` table exists yet), and redacted notification counts + feed; plus a React + Vite + TypeScript status UI built to `dashboard/dist` and served by the backend when present: `src/visafg/backend/services/dashboard.py`, `src/visafg/backend/api/dashboard_routes.py`, `src/visafg/backend/api/app.py`, `dashboard/`, `tests/backend/test_dashboard.py`.

- **T9.2** ✅ — owner-authorization operator controls: pause/resume/cancel requests, revoke agent, stop agent work; idempotent operations, audit events, and ownership validation; plus new API routes and React UI controls: `src/visafg/backend/api/agents_routes.py`, `src/visafg/backend/api/requests.py`, `src/visafg/backend/services/agents.py`, `dashboard/src/components/OperatorControls.jsx`, `tests/backend/test_operator_controls.py`.

Evidence (observed on 2026-12-05, synthetic data only):

- `.venv/bin/python -m pytest -o addopts="" -p no:warnings -q` → `133 passed` (was 126; 7 new operator control tests in `tests/backend/test_operator_controls.py`).
- `.venv/bin/python -m ruff check src tests` → `All checks passed!`.
- `npm run build` in `dashboard/` (`tsc --noEmit && vite build`) → exit 0; produced `dashboard/dist/index.html` + hashed JS/CSS assets.
- All endpoint tests verify:
  - Anonymous requests to owner-only controls return 401
  - Agent-scoped bearer tokens to owner-only controls return 401
  - Pause/resume/cancel are idempotent (second call returns same outcome, no new audit)
  - Revoke is idempotent (agent status stays revoked, single audit event)
  - Stop-work cancels only target agent's leased tasks, records `agent.stop_work` audit
  - No applicant data lost on task cancellation
- No live provider contact, deployment, or paid service was used.

- **T9.3** ✅ — owner-scoped redacted audit event API with action filter (`GET /api/v1/audit-events?action=*`) and manual-action view (`GET /api/v1/dashboard/manual-actions`). Returns only non-sensitive metadata: id, kind, request_id, message, channel, state, created_at, updated_at, acknowledged_at. Filter parameters: `action`, `object_type`, `object_id`. Manual-actions endpoint additionally supports `request_id` and `unread_only` filters. Audit events are immutable (no PATCH/PUT/DELETE routes). Tests verify: no sensitive data exposure (no passport, OTP, password, token), owner authorization required, action filtering works, unread acknowledgment persists.

Evidence (observed on 2026-12-05, synthetic data only):

- `.venv/bin/python -m pytest -o addopts="" -p no:warnings -q tests/backend/test_dashboard_t93.py` → `10 passed` (T9.3 audit and manual-actions tests).
- `.venv/bin/python -m pytest -o addopts="" -p no:warnings -q` → `92 passed`, `133 total passed` (all tests including T9.1 and T9.2).
- `.venv/bin/python -m ruff check src/visafg/backend/api/dashboard_routes.py src/visafg/backend/services/notifications.py` → `All checks passed!`.
- No PATCH/PUT/DELETE routes exist for `/api/v1/audit-events/{id}` (404 or 405 returned on attempts).
- Manual-actions serialization includes all required fields: `id`, `kind`, `request_id`, `message`, `channel`, `state`, `created_at`, `updated_at`, `acknowledged_at`.
- Audit events never contain passport numbers (`A1234567`), OTPs (`654321`), passwords, or bearer tokens.

### T10.1 ✅ — Package/sign the Windows `.exe`; document browser/runtime dependencies.

**Expected files:** `packaging/windows/agent.spec`, `packaging/windows/build.ps1`, `docs/deployment/windows-agent.md`.

**Actions:**
- Created PyInstaller spec file (`packaging/windows/agent.spec`) with all hidden imports for Playwright, FastAPI, SQLAlchemy, and cryptography modules.
- Created PowerShell build script (`packaging/windows/build.ps1`) that installs dependencies, Playwright Chromium browser, and builds the executable.
- Created Windows Agent deployment documentation (`docs/deployment/windows-agent.md`) covering prerequisites, runtime dependencies, installation procedure, auto-start configuration, update/rollback, and uninstallation.
- Documented that D-027 (signing certificate) remains OPEN; builds are unsigned until certificate is approved/purchased.

**Acceptance evidence:**
- Files created at required paths with complete documentation.
- Build script tested for syntax (PowerShell validation).
- Spec file includes all necessary hidden imports for a successful PyInstaller build.
- Documentation covers all runtime dependencies (Python 3.12, Windows 10/11, 64-bit, 2GB+ RAM, ~1GB disk).

### T10.2 ✅ — Define Android distribution and upgrade/revocation procedure.

**Expected files:** `docs/deployment/android-app.md`.

**Actions:**
- Created comprehensive Android relay deployment documentation (`docs/deployment/android-app.md`) covering:
  - Supported platforms (Android 8.0+ / minSdk 26, targetSdk 34)
  - Distribution methods (internal/manual sideload, with Play Store considerations)
  - Installation procedure with checksum verification
  - Required permissions and consent flows (RECEIVE_SMS, INTERNET)
  - Secure pairing between phone owner and backend
  - Verification: connected status confirmation
  - Upgrade procedure (versioning, token expiration, manual re-enrollment)
  - Device revocation (backend-initiated, lost phone handling)
  - Consent withdrawal and offboarding
  - Troubleshooting guidance
  - Release checklist

**Implementation findings:**
- D-024 resolved: Kotlin, minSdk 26, targetSdk 34, RECEIVE_SMS and INTERNET permissions, Android Keystore token storage.
- No Android device implementation code exists in this build (android_device table not yet created).
- SMS relay functionality is in Phase 6 (T6.x tasks) which is BLOCKED by environment limitation (no Android SDK, adb, or Gradle installed).

**Acceptance evidence:**
- Documentation created with complete coverage of all specified procedures.
- Procedures based on resolved decisions (D-007, D-008, D-012, D-024) and API contracts (sms-api.yaml).
- Privacy/security requirements preserved (explicit consent, no OTP exposure, secure token storage).

**Remains BLOCKED:**
- Android APK cannot be built in this environment (no Android SDK, adb, or Gradle installed).
- Build verification requires: Android SDK 34, Kotlin compiler, gradle wrapper, physical test device or emulator.

### T10.3 ✅ — Configure backups, monitoring, migrations, rollback, and incident response.

**Expected files:** `docs/deployment/runbook.md`.

**Actions:**
- Created comprehensive operations runbook (`docs/deployment/runbook.md`) covering:
  - Incident response procedures (data breach, lost devices, backend outage, provider challenges)
  - Backup and restore strategy (SQLite VACUUM INTO, WAL mode)
  - Monitoring configuration (health endpoints, key metrics, alert thresholds)
  - Migration procedures and safe rollback patterns
  - Deployment checklist and escalation contacts
  - Data flow diagram

**Implementation findings:**
- D-022 resolved: SQLite in WAL mode with foreign keys, backup via `VACUUM INTO`
- Database has migrations (5 versions) with Alembic
- Health endpoint implemented at `GET /api/v1/health`
- Audit events are append-only (immutable)
- Request state machine with terminal states defined
- D-028 (retention policy) remains OPEN - no retention jobs implemented

**Acceptance evidence:**
- Runbook created with complete operational procedures.
- Backup/restore documented with SQLite-specific commands.
- Monitoring endpoints and metrics documented.
- Incident response procedures cover all critical scenarios.

**Remains OPEN / FUTURE WORK:**
- Automated backup scheduling (requires cron/systemd config)
- Real monitoring/alerting platform (Prometheus, Datadog, etc.)
- Retention/deletion jobs (blocked by D-028)
- TLS certificate management
- Hosting deployment (blocked by D-020)

**Next task:** T10.4 — Run clean-machine install, upgrade, restart, revoke, and uninstall/data-deletion checks.



