# VisaFG Appointment Coordination — Specification Candidate

**Specification status:** `APPROVED FOR IMPLEMENTATION` (owner approval, 2026-12-05; was `READY FOR APPROVAL — IMPLEMENTATION NOT AUTHORIZED`)

This document defines the product behavior. Implementation is authorized as of 2026-12-05. It does not authorize live-provider access, deployment, or production credentials. Unresolved decisions remain `OPEN` in [`decisions.md`](decisions.md).

## 1. Objective

Build a low-cost, centrally managed system for organizing and monitoring VisaFG appointment requests for one client who may have a large family and many acquaintances. The system must let the client manage applicant data centrally, optionally organize people into valid groups of one to five for site requests, monitor many independent requests, isolate each request's browser session, and coordinate consent-based Android SMS verification devices.

The system is an assistance and coordination tool. It must not be designed as a payment, money-collection, or e-commerce system. There is no Payment Gateway, Payment Module, invoice flow, wallet, checkout, or financial ledger in scope.

## 2. Confirmed client requirements

These are confirmed product requirements from the current request and must not be silently removed or weakened:

- The product manages and monitors VisaFG appointment requests.
- There is no electronic payment or money collection inside the product; payment integration and payment modules are out of scope.
- The client may manage a large population of family members and acquaintances, including up to about 20 children plus spouses, siblings, and other relatives. The specification must not impose a total-population cap based on the five-person site limit.
- The system centrally manages many applicants and booking requests instead of requiring separate manual entry and management for every individual.
- Each provider booking request supports one to five applicants. Larger groups are represented as multiple linked booking requests, each containing at most five applicants.
- Each booking request is independent and has its own data, settings, state, history, and browser session.
- Multiple independent requests must be trackable and runnable at the same time. The number of simultaneously active browser sessions is controlled by configured device capacity and actual site operating limits; this does not change the independence or count of requests.
- Phone numbers and Android devices used for verification must be managed, linked to the correct request context, and used only with the phone owner's consent and privacy protection.
- The solution consists of a Windows Desktop Agent, Central Backend, Web Dashboard, and Android SMS Application.
- The Android application sends eligible verification events to a lightweight HTTPS Gateway/Webhook operated as part of the Central Backend. The Windows Agent receives the matching event through an authenticated outbound connection to the backend; the client laptop does not need a public inbound port.
- The supported desktop baseline is Windows 11. Android support is broad across ordinary Android phones, with the exact minimum Android version treated as an implementation compatibility detail rather than a product-scope blocker.
- The solution should be as low-cost as reasonably possible. Any paid service or hosting choice requires explicit approval.

## 3. Confirmed safety and provider boundaries

- The target site is `https://appointment.visafg.com/`.
- The client confirms that the intended use and operating method are authorized within the project scope. The system must still use the approved integration surface, respect actual site limits, and stop safely when the site presents a challenge or restriction.
- No CAPTCHA solving/bypass, anti-bot or queue bypass, rate-limit evasion, fingerprint spoofing, identity/network rotation for evasion, unauthorized scraping, or account/session multiplication for evasion may be designed.
- The system must stop and require manual handling when a challenge/block/rate limit appears, a field is missing or ambiguous, or the outcome is uncertain.
- The system must not make an appointment confirmation action on behalf of the client. The exact provider confirmation flow is not specified; the client performs any final provider action manually.
- Synthetic data and a local mock provider remain the default test boundary; a live test environment requires explicit operational approval.

## 4. Product shape

### Windows Desktop Agent

Runs on the client's Windows device, is delivered as an `.exe`, starts with Windows, coordinates assigned local tasks, manages request-scoped browser sessions, reports health to the backend, and pauses safely when a manual action is required.

### Central Backend

Stores and coordinates requests, applicant records, relationships, documents/checklists, phone/device links, task state, availability history, notifications, audit events, and agent/device status. It is the central source of truth for the dashboard and distributed work. Exact hosting and database technology are `OPEN`.

### Web Dashboard

Provides the client with central views and controls for people, groups, requests, sessions, phone/device enrollment, availability, task state, notifications, manual actions, and audit history. It must never expose raw OTP/SMS content or secrets by default.

### Android SMS Application

Installed only with the phone owner's informed consent. It associates an enrolled device and phone context with eligible verification events, sends them by HTTPS POST to the backend Gateway/Webhook, supports delivery acknowledgement/retry/revocation, and does not become a general-purpose SMS archive.

### MVP verification flow

1. The Windows Agent has an active request and an explicitly armed verification context.
2. The provider sends a verification SMS to the phone linked to that request.
3. The Android app identifies the eligible verification message and sends a short-lived authenticated event to the backend HTTPS Webhook.
4. The Gateway validates the device, phone/request context, armed window, and idempotency key, then places the event in a short-lived delivery queue.
5. The Windows Agent polls the backend over HTTPS from the client laptop, receives the event, verifies the request/session binding, and places the code into that request's visible browser session.
6. The code is discarded after processing. Durable records contain only redacted delivery status and reason.
7. The system stops before the provider's final action, which remains manual.

## 5. Scope and boundaries

### In scope

- A central people/applicant registry with relationships and request membership.
- Grouping a large population into one or more provider-valid booking requests of 1–5 applicants.
- Independent lifecycle and history for each request.
- Availability monitoring and matching within the client-confirmed authorized operating scope.
- Request-scoped browser session isolation.
- Windows Agent, Backend, Dashboard, Android relay, notifications, observability, recovery, and low-cost deployment planning.
- Consent, enrollment, revocation, and privacy controls for phones and Android devices.

### Out of scope

- Payment Gateway, Payment Module, payment collection, invoices, checkout, wallet, refund, or financial reporting.
- Automatic provider confirmation, payment, or any unverified provider-facing action.
- CAPTCHA/anti-bot/queue/rate-limit bypass or other evasion.
- A total applicant limit of 5. The limit is per provider request only.
- Any unapproved integration surface or behavior that exceeds the client-confirmed operating scope.

## 6. Functional requirements

### People, family, and grouping

- **FR-001:** The system shall maintain a central applicant/person registry that can represent many people without a product-level total-count limit of five.
- **FR-002:** The system shall support family and acquaintance relationships, including children, spouses, siblings, parents, and other owner-defined relationship values without assuming a fixed family size.
- **FR-003:** The system shall allow one person to be considered for multiple booking requests only through explicit, auditable membership; it shall not duplicate or silently overwrite the person's master data.
- **FR-004:** The system shall create a Booking Request containing one to five applicants and reject a request with zero or more than five applicants.
- **FR-005:** The system shall optionally support a batch/grouping workflow that divides a larger selected population into multiple linked booking requests, with configurable group sizes from one to five and a clear remainder group.
- **FR-006:** The grouping workflow shall show the proposed groups before creation and shall preserve the source population, group order/labels, membership, and link between related requests.
- **FR-007:** Editing one linked request shall not silently edit another linked request; shared master-person changes must be explicit and auditable.
- **FR-008:** The system shall support request-specific document/checklist requirements and identify missing or expired items without storing arbitrary files unless separately approved.

### Booking request lifecycle

- **FR-009:** The system shall create, edit, duplicate-as-new, pause, resume, cancel, and inspect booking requests independently.
- **FR-010:** Each request shall store its own center/city, date preference, applicants, phone reference, device context, settings, session reference, status, timestamps, and history.
- **FR-011:** The system shall support at least `draft`, `ready`, `monitoring`, `queued`, `running`, `waiting_manual`, `needs_manual`, `paused`, `completed`, `cancelled`, and `failed` request states.
- **FR-012:** State transitions shall be explicit, validated, auditable, and initiated only by an authorized actor or a documented system event.
- **FR-013:** Multiple requests shall be visible and independently filterable in the dashboard, including large batches and their parent/group relationships.
- **FR-014:** A request shall support at least an any-available preference and a chosen-date preference; exact date semantics follow the selected provider integration.
- **FR-015:** A request shall have one or more independent task attempts, with retry state and manual intervention history kept separate from other requests.

### Availability and provider boundary

- **FR-016:** The system shall monitor only the provider surface selected for the client-confirmed authorized operating scope and shall respect actual site limits.
- **FR-017:** The provider adapter shall use the integration surface selected during technical design; the product specification does not assume that an official API exists.
- **FR-018:** The system shall normalize availability observations, match them against request preferences, deduplicate repeated observations, and preserve source/time context.
- **FR-019:** Provider challenges, blocks, rate limits, unavailable permissions, missing/ambiguous fields, and uncertain outcomes shall pause the affected request and create a manual-action state.
- **FR-020:** The system shall never implement or attempt evasion, CAPTCHA solving/bypass, identity/network rotation for evasion, automatic confirmation, or payment.

### Browser sessions and agent work

- **FR-021:** Each booking request shall have a distinct browser session/profile boundary for cookies, local storage, navigation state, and entered data.
- **FR-022:** The session manager shall prevent cross-request session reuse, expose ownership and state, and recover abandoned sessions safely.
- **FR-023:** The Windows Agent shall execute only backend-assigned work, report progress/health, honor pause/stop/revoke commands, run the configured number of parallel sessions within device/site limits, and recover idempotently after restart or network loss.
- **FR-024:** Any provider-facing preparation shall be visible to the client and shall stop before the provider's final action; the system shall not assume the label or mechanics of that action.

### Phone and Android SMS verification

- **FR-025:** The system shall maintain phone records separately from people and requests, with an explicit owner/consent status and protected display.
- **FR-026:** An Android device shall be enrolled, linked to a phone context, and activated only after the phone owner consents; revocation shall invalidate future delivery.
- **FR-027:** The relay shall accept only events that pass the approved sender, armed-flow, request/device association, and verification-code policy.
- **FR-028:** Raw SMS bodies and OTP values shall not be stored in ordinary durable records, logs, screenshots, fixtures, notifications, or support bundles.
- **FR-029:** The backend HTTPS Webhook shall reject unknown/revoked devices, invalid credentials, replayed events, expired verification windows, and mismatched request/phone context.
- **FR-034:** The Android app shall send eligible verification events to the backend Gateway/Webhook using an authenticated HTTPS request with an idempotency key.
- **FR-035:** The Windows Agent shall receive verification events through authenticated outbound HTTPS polling and shall bind each event to exactly one request and Browser Session before using it.
- **FR-036:** Gateway delivery shall acknowledge accepted/rejected events without exposing raw SMS or OTP content in ordinary responses, logs, or durable history.

### Dashboard, notification, and operations

- **FR-030:** The dashboard shall show the central people registry, linked groups, requests, applicant counts, request state, assigned agent, session state, device/phone status, last activity, errors, next action, and manual-action requirements.
- **FR-031:** The system shall notify the client about matching availability, manual action, provider challenge/block, task failure, agent/device health, and revocation events through an approved channel.
- **FR-032:** Notifications shall be redacted, deduplicated, access-controlled, and free of secrets and raw applicant identity data by default.
- **FR-033:** The client shall be able to pause a request, stop assigned work, revoke a device, invalidate a session, and acknowledge a manual action.

## 7. Non-functional requirements

- **NFR-001 Safety:** Provider controls and human control are hard boundaries and cannot be disabled through normal configuration.
- **NFR-002 Privacy:** Minimize collection; protect applicant, phone, device, session, and verification data; define retention/deletion before implementation.
- **NFR-003 Isolation:** Requests, groups, people, sessions, agents, phones, and devices have explicit scopes and testable boundaries.
- **NFR-004 Reliability:** Restarts, duplicate delivery, retries, partial failures, and network loss converge without duplicate provider actions or hidden state.
- **NFR-005 Observability:** State transitions and external interactions have safe correlation IDs, timestamps, source, outcome, and redacted error categories.
- **NFR-006 Scale:** The data model and workflows shall support a large population and many linked requests; exact capacity targets are `OPEN`.
- **NFR-007 Cost:** Prefer free/open-source and low-cost services; every paid dependency requires explicit approval and a lower-cost alternative assessment.
- **NFR-008 Compatibility:** Windows 11 is the desktop baseline; the Android app targets broad compatibility with ordinary Android devices, with exact minimum API/device support defined during implementation.
- **NFR-009 Maintainability:** Every implementation task must map to requirements, contracts, tests, and acceptance evidence.

## 8. User stories and acceptance criteria

### US-001 — Maintain a large central population (P0)

As the client, I want one central registry for many family members and acquaintances so I do not re-enter the same person for every request.

Acceptance criteria:

- The registry accepts at least a synthetic population of 25 people in a test scenario, including 20 children and other relationships, without applying a total-count limit of five.
- A person can be linked to a request without duplicating the master record.
- Access, edits, and relationship changes are auditable and redacted in logs.

### US-002 — Split a large population into valid provider groups (P0)

As the client, I want to select many people and divide them into valid groups so each site request contains no more than five applicants.

Acceptance criteria:

- Selecting 21 synthetic people with group size 5 produces four groups of 5 and one group of 1, with no missing or duplicated membership.
- A proposed grouping is previewed before creation.
- Each resulting request has 1–5 applicants and retains a parent batch/group link.
- Re-running the grouping operation with the same idempotency key does not create duplicate requests.

### US-003 — Manage requests independently (P0)

As the client, I want each request to have independent data and state while seeing all requests centrally.

Acceptance criteria:

- Two linked requests can have different centers, preferences, phone contexts, states, and histories.
- Pausing or cancelling one request does not change another request.
- The dashboard filters individual requests and the complete linked batch.

### US-004 — Isolate browser sessions (P0)

As the client, I want each request to have its own browser session so data cannot mix.

Acceptance criteria:

- Two synthetic requests use distinct session/profile identifiers and storage boundaries.
- A session cannot be assigned to a different request without an explicit invalidation/recreation event.
- Restart and abandoned-session recovery do not merge cookies, local storage, or entered data.

### US-005 — Monitor permitted availability (P0)

As the client, I want matching availability recorded and surfaced without violating provider controls.

Acceptance criteria:

- Against a local mock, a new matching observation is recorded once and repeated observations are deduplicated.
- A challenge/block/rate-limit simulation pauses the request and produces a manual action.
- The selected adapter respects configured operating limits and does not attempt evasion.

### US-006 — Relay verification safely (P0)

As a consenting phone owner, I want an enrolled Android device to relay only eligible verification events to the correct request context.

Acceptance criteria:

- A consented, enrolled, non-revoked device can deliver a synthetic eligible event.
- Wrong sender, unarmed flow, expired window, revoked device, replay, or mismatched request context is rejected.
- Raw SMS and OTP values are absent from durable records, logs, screenshots, and notifications.

### US-007 — Operate and recover the system (P1)

As the client, I want to understand failures and recover safely.

Acceptance criteria:

- The dashboard shows next action and manual-action reason for every paused/failed request.
- Agent/backend/device restart and network-loss simulations do not duplicate tasks or provider actions.
- The client can pause a request, stop work, revoke a device, and invalidate a session.

## 9. Request state model

```text
draft -> ready -> queued -> running -> monitoring
  |       |       |         |           |
  |       |       |         v           v
  |       |       +----> waiting_manual / needs_manual
  |       |                             |
  v       v                             v
paused <----------------------------- ready
  |
  +--> cancelled
running/monitoring --> completed
any active state ----> failed (retryable or terminal reason recorded)
```

Rules:

- `draft` is incomplete; `ready` is valid for scheduling; `queued` waits for an assignment; `running` has an active lease; `monitoring` represents an approved monitoring activity; `waiting_manual`/`needs_manual` require client action.
- `paused`, `cancelled`, and `completed` cannot run work until an explicit valid transition occurs; cancellation is terminal unless a new request is created.
- Retryable failures create a new attempt with an idempotency key and backoff; terminal failures require manual review.
- Every transition records actor/source, reason, correlation ID, and timestamp.

## 10. Data and privacy requirements

Sensitive applicant identity, phone numbers, device credentials, cookies, access tokens, SMS bodies, and OTPs require protected handling. OTP content may exist only in short-lived processing needed for an explicitly armed flow. Durable records contain redacted status/reason and identifiers, never the raw message or code.

The system must support consent, revocation, access control, retention/deletion, and audit review. Legal basis, data controller, retention duration, hosting jurisdiction, and export/deletion procedure remain `OPEN` in D-019.

## 11. Deferred and prohibited features

- Payment or money collection: prohibited by scope.
- Automatic provider confirmation: not a product requirement; provider final-action behavior is unknown and manual control is mandatory.
- The exact provider integration surface, hosting vendor, authentication details, Android minimum API, notification channel, capacity targets, and concurrency defaults remain technical design choices; none changes the confirmed product scope or the Gateway/Webhook flow.

## 12. Traceability

Use IDs `FR-*`, `NFR-*`, `US-*`, `SC-*`, and `D-*`. The specification review file records whether each acceptance area is covered and which unresolved decisions block approval.
