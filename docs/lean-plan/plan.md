# VisaFG Appointment Coordination — Project Plan

Planning baseline only. It does not authorize application code, deployment, or production credentials.

## 1. Project Vision and Scope

The product is a Windows-centered hybrid coordinator for multiple VisaFG appointment requests. The Windows Agent performs local, user-visible work; the Central Backend coordinates data, tasks, device events, notifications, and dashboard state; the Android app is a consent-based SMS relay. Provider integration is conditional, challenge-aware, and never an evasion mechanism.

## 2. Functional Requirements

The complete requirement set is in [`spec.md`](spec.md). The vertical slices are request/applicant management, availability monitoring, safe task assignment, isolated visible sessions, SMS relay, notifications/dashboard, recovery, and packaging.

## 3. Non-Functional Requirements

Safety, privacy, isolation, reliability, observability, compatibility, maintainability, and cost constraints are listed as `NFR-*` in [`spec.md`](spec.md). Exact SLOs, retention, hosting, and concurrency targets remain `OPEN`.

## 4. System Architecture

- **Central Backend:** API, lightweight HTTPS SMS Gateway/Webhook, authentication/authorization, request/application service, scheduler, queue, device registry, notification orchestration, audit/event store, and dashboard API. The Gateway is a small relay endpoint, not a large compute server.
- **Windows Desktop Agent:** local controller, protected cache, agent identity, task executor, browser-session manager, visible form workflow, health reporter, and recovery supervisor.
- **Android SMS Application:** consent/enrollment UI, SMS receiver, narrowly scoped parser, protected short-lived queue, authenticated HTTPS Webhook client, delivery acknowledgement/retry, and replay protection.
- **Dashboard:** operator-facing web UI consuming backend APIs; no direct access to agent files or raw SMS.
- **Provider boundary adapter:** isolated integration boundary for the client-confirmed authorized workflow. It respects actual site limits, stops on challenges, and never performs the provider's final confirmation action.

Technology choices are proposals, not requirements. Candidate options may include a supported backend runtime, relational database, visible-browser library, Kotlin Android app, and Windows packaging tool. The selected stack must be recorded in `decisions.md` before implementation.

## 5. Architecture Diagram

```mermaid
flowchart LR
  O[Owner / Operator] --> D[Dashboard]
  O --> W[Windows Desktop Agent]
  P[Provider public/permitted surface] <-- conditional, human-visible --> W
  D --> B[Central Backend]
  W <--> B
  A[Consent-based Android SMS App] -->|HTTPS POST verification event| G[Lightweight Gateway / Webhook]
  G --> B
  B --> DB[(Primary database)]
  B --> Q[Task queue / scheduler]
  B --> N[Notification provider]
  B -->|outbound HTTPS polling| W
  W --> L[(Local protected cache)]
  W --> S[Per-request browser profiles]
```

Trust boundaries: provider, dashboard/API, Android/Gateway, agent/backend, and local storage. Each boundary requires authentication, authorization, validation, redaction, rate controls, and safe failure behavior. The Windows Agent uses an outbound connection, so the client laptop does not need a public inbound port.

## 6. System Modules and Responsibilities

| Module | Responsibility | Must not do |
|---|---|---|
| Identity/access | Owner, agent, device identities and scopes | Share tokens across devices |
| Request service | Requests, applicants, preferences, documents, state | Mix records across requests |
| Availability service | Adapter, normalization, matching, sightings | Bypass controls or submit |
| Task service | Durable lifecycle, leases, idempotency | Create duplicate active work |
| Agent gateway | Registration, heartbeat, task delivery/results | Trust an unverified agent |
| Session manager | Per-request profile lifecycle | Use shared profiles to evade limits |
| SMS ingestion | Device validation and redacted events | Persist raw SMS/OTP |
| Notifications | Redacted alerts, deduplication, delivery status | Send secrets by default |
| Dashboard | Status, controls, manual actions, audit views | Read agent filesystem directly |
| Observability | Safe events, metrics, correlation, health | Log credentials or applicant secrets |
| Packaging/deployment | Releases, upgrades, rollback | Ship embedded secrets |

## 7. Database Design and Relationships

The proposed relational model is in [`database.md`](database.md). Core entities are `operator`, `person`, `request_batch`, `request_batch_member`, `booking_request`, `applicant`, `applicant_document`, `phone_contact`, `agent`, `browser_session`, `task`, `availability_sighting`, `android_device`, `verification_window`, `verification_event_redacted`, `notification`, `audit_event`, and `outbox_message`. The five-applicant constraint applies to each provider-shaped request, not to the central population.

Invariants: one request has 1–5 applicant memberships; each membership belongs to one request while a person may have multiple explicit memberships; a session belongs to one request and one agent; a device is revocable; a verification event is accepted only within an armed window; task delivery is idempotent; raw SMS/OTP is not a durable entity.

## 8. Backend API Design

The initial contract outline is in [`contracts/api-contracts.md`](contracts/api-contracts.md). APIs are versioned, authenticated, idempotent where retried, and return safe error codes. Provider-specific endpoints and the exact authentication mechanism remain `OPEN`.

Core resource groups: `/people`, `/request-batches`, `/requests`, `/applicants`, `/tasks`, `/agents`, `/android-devices`, `/verification-windows`, `/verification-events`, `/availability`, `/notifications`, `/audit-events`, and `/health`. There are no payment or money-collection resources. Dashboard, agent, and Android Gateway APIs have separate scopes even if they share a transport.

## 9. Windows Agent Architecture

Planned layers: bootstrap/update-safe launcher, local configuration, protected cache, agent identity, backend client, task runner, request/session isolation, provider adapter, visible browser controller, manual-action gate, telemetry, and recovery supervisor.

The agent starts automatically, obtains leases before work, renews heartbeats, persists safe checkpoints, and releases/invalidates leases on shutdown. It may run multiple request sessions in parallel up to the configured capacity limit. Offline behavior is `OPEN` and must not invent backend state or continue risky provider actions.

## 10. Android SMS Application Architecture

Planned components: enrollment/consent screen, device identity/token storage, narrowly scoped SMS receiver, sender/code policy, armed-flow check, protected short-lived queue, authenticated HTTPS Webhook delivery, acknowledgement/retry with idempotency key, and revocation response.

Windows 11 is the desktop baseline. Android targets broad compatibility with ordinary Android phones; exact minimum API, permissions, distribution method, and background execution behavior are implementation details to validate without changing the product flow.

## 11. Browser Session Management

Each request receives a distinct logical session and profile boundary. The manager must define profile creation/cleanup, OS protection, lease ownership, crash recovery, maximum session count, retention, and human resume behavior. Isolation is for correctness and data separation, never for evading provider limits. The selected adapter must stay within the client-confirmed authorized scope and actual site limits.

## 12. Task Scheduling and Queue Management

Use durable states such as `queued`, `leased`, `running`, `waiting_manual`, `succeeded`, `failed_retryable`, `failed_terminal`, and `cancelled`. Every task has an idempotency key, request scope, lease expiry, attempt count, safe retry policy, and correlation ID.

The scheduler supports parallel request tasks and enforces a configurable active-session limit based on device capacity and actual site operating limits. Assignment is capability- and lease-based, with fairness, cancellation, idempotency, and safe backoff controls.

## 13. Notifications and Monitoring

Notify on matching availability, manual action, challenge/block, agent/device health, task failure, and deployment/revocation events. Messages are redacted, rate-limited, deduplicated, and correlated. Provider/channel, recipient model, escalation, retention, and thresholds are `OPEN` except that secrets are excluded by default.

## 14. Security and Privacy

Threat-model the dashboard, API, agent, Android app, provider boundary, local storage, and logs before implementation. Required controls include least privilege, device revocation, secret rotation, TLS where networked, validation, replay protection, auditability, redaction, retention/deletion, and no secrets in source control. Legal basis, data controller, retention, hosting jurisdiction, and privacy notice are `OPEN`.

## 15. Testing Strategy

Use synthetic data and local mocks until an approved live test environment exists. Required layers are unit, schema/contract, backend integration, agent/backend integration, Android relay, session isolation, local end-to-end, security/privacy, recovery, and packaging/install tests. Rules and evidence format are in [`testing.md`](testing.md).

## 16. Deployment Architecture

The target topology is not selected. Candidates include a private low-cost hosted backend or an owner-approved private deployment. Production design must cover TLS, backups, migrations, monitoring, secrets, enrollment, rollback, and disaster recovery. Hosting, regions, database service, notification provider, and cost ceiling are `OPEN`.

## 17. Windows EXE Packaging

The Windows Agent will be a signed/reproducible release artifact with configuration separate from the binary. The release plan must cover browser/runtime dependencies, first-run enrollment, auto-start, upgrade/rollback, crash recovery, support-bundle redaction, code signing, uninstall, and data deletion. Packaging technology is provisional.

## 18. Development Roadmap

The dependency-ordered small phases are in [`tasks.md`](tasks.md). Every phase includes bounded tasks, expected files, prerequisites, test method, acceptance criteria, and an exit result. Current work remains documentation-only until explicit approval.

## 19. Risks and Open Questions

`decisions.md` is authoritative. Remaining design questions are hosting, data/authentication, provider integration surface, capacity defaults, Android feasibility, notification channel, privacy operations, and release/support model. These refine implementation design and must not contradict the resolved product decisions.
