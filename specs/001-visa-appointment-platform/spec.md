# Feature Specification: Visa Appointment Coordination

**Status:** Draft planning baseline; P0 decisions remain open.  
**Date:** 2026-12-04

## Context

Operators need to coordinate individual and family visa appointment requests, including applicant details, appointment preferences, phone-based verification, and a Windows workstation that can stay connected continuously. A request may cover one or more applicants (examples discussed: one person, family of three, or five). Appointment preference can be any available date or a date selected by the client. The same phone number may be reused across requests, so verification routing must be explicit and safe.

The user asked for a Windows EXE, Android phones with a relay app installed on participating devices, a backend, and separate browser sessions per booking. The system is not authorized to evade the appointment provider's controls. Whether the provider permits automation or exposes an API remains unresolved.

## Goals

- Manage applicants and family/group booking requests without mixing records.
- Capture flexible date preferences and track request state transparently.
- Associate a request with a selected phone/device and route verification status only to its intended request.
- Provide an operator dashboard and a resilient Windows desktop agent, designed for continuous operation and recovery.
- Provide a documented Android SMS relay for enrolled phones, subject to Android permissions and applicable platform policies.
- Keep a provider integration boundary that can operate in manual-assist mode unless an authorized integration is confirmed.

## Non-goals

- Guaranteeing or purchasing appointments, or representing the provider.
- Circumventing CAPTCHA, anti-bot checks, queues, quotas, or rate limits; fingerprint spoofing; IP/proxy rotation to evade restrictions; or unauthorized scraping.
- Assuming an undocumented provider API or automating a provider workflow without written authorization.
- Building a public customer portal or accepting payments in the first release.

## User roles

- **Administrator:** manages users, devices, policy settings, retention, and audit access.
- **Operator:** manages assigned applicants and requests, monitors status, and performs human-confirmed steps.
- **Desktop agent owner:** enrolls and monitors the Windows machine and its isolated booking sessions.
- **Android device owner:** enrolls a phone, grants required permissions, and can pause/revoke relay.
- **Client/applicant:** provides information and preferences through an operator; direct app access is not yet specified.

## User stories and acceptance criteria

### US-1 Applicant records (P1)

As an operator, I can create and update an applicant record so that a booking request references the correct person.

- Required fields are validated and sensitive values are masked in ordinary views.
- Duplicate detection warns before creating a likely duplicate; it does not merge without confirmation.
- Access is limited to authorized operators/admins and recorded in the audit trail.

### US-2 Group booking request (P1)

As an operator, I can create a request with one or more applicants so a family/group is handled as one coordinated request.

- A request has one or more uniquely linked applicants, one lifecycle state, and one booking-specific work/session identity.
- Changes to membership are audited and do not alter other requests.
- Examples with 1, 3, and 5 applicants are representable; a maximum group size is OPEN pending provider rules.

### US-3 Appointment preference (P1)

As an operator, I can select “any available” or a requested date/range on behalf of the client.

- The preference mode is explicit; date inputs use the configured provider/local timezone.
- Invalid, past, or contradictory ranges are rejected according to a documented policy.
- The system does not claim availability unless supported by an authorized source and timestamp.

### US-4 Request monitoring (P1)

As an operator, I can see each request’s state, next action, last update, and error so that I can intervene.

- State transitions are validated and audited with actor, time, and reason.
- Provider interaction state distinguishes manual action, authorized integration, challenge, and error.
- A provider challenge or ambiguous outcome pauses the request and asks for a human; it is never bypassed.

### US-5 Independent desktop work sessions (P1)

As an agent owner, I can start, stop, inspect, and recover a session for one booking without affecting another booking.

- Each session has a unique booking binding, isolated browser profile/storage, process health, and scoped logs.
- Stopping or crashing one session leaves other sessions and backend records intact.
- Isolation is for data separation and correctness only; session concurrency is disabled until provider rules are reviewed.

### US-6 Device enrollment and SMS relay (P1)

As an Android device owner, I can explicitly enroll, pause, or revoke a phone’s relay.

- Enrollment binds a device to an authenticated owner and declared phone number; revocation invalidates its credentials.
- The relay transmits only the minimum message metadata/content needed for an explicitly armed verification flow.
- Messages are routed only when a unique active request/device/phone binding exists; otherwise they are quarantined/redacted and require operator resolution.
- OTP values do not appear in routine logs or analytics and are removed after the configured short verification window.
- Permission denial, offline state, duplicate delivery, and revoked credentials are visible and safe.

### US-7 Operator dashboard (P1)

As an operator, I can find requests and view device/agent health and recent audit events.

- Search and filters do not expose records outside the operator’s scope.
- Health and last-seen times are visible for desktop agents and Android devices.
- Audit views redact sensitive fields and OTPs.

### US-8 Recovery and notifications (P2)

As an operator, I receive actionable notices when a request needs human input or a device/agent is offline.

- Duplicate/replayed events do not create duplicate state changes or alerts.
- Notification delivery failures remain visible and retry safely.

## Functional requirements

- **FR-001** The system shall authenticate users and enforce administrator/operator permissions on every protected operation.
- **FR-002** The system shall create, view, update, archive, and delete applicant data under an approved retention policy.
- **FR-003** The system shall create a request with one or more applicants and validate provider-specific group-size rules once known.
- **FR-004** The system shall store “any available” or explicit date/range preferences with timezone and provenance.
- **FR-005** The system shall enforce a documented request state machine and audit each transition.
- **FR-006** The system shall bind at most one active isolated desktop session to a request unless a future approved design states otherwise.
- **FR-007** The system shall allow an authorized user to start, stop, observe, and recover each desktop session independently.
- **FR-008** The system shall enroll, pause, rotate, and revoke Android relay device credentials without exposing secrets to the user interface.
- **FR-009** The system shall route SMS/verification events only through an unambiguous active binding and reject replayed events idempotently.
- **FR-010** The system shall redact sensitive data and OTPs from application, crash, analytics, and support logs.
- **FR-011** The system shall provide operator search, status, device health, and audit views subject to authorization.
- **FR-012** The system shall pause for human action on provider challenges, uncertain submissions, or unsupported flows.
- **FR-013** The system shall support Windows 10/11 packaging as a signed/verified installer or EXE with update and rollback strategy documented before release.
- **FR-014** The system shall expose backend and device/agent interfaces as versioned, documented contracts.
- **FR-015** The system shall provide export, deletion, and retention controls consistent with approved law, provider terms, and operating region.

## Non-functional requirements

- **NFR-001 Security:** TLS for network traffic; encryption at rest for sensitive data; role checks; auditable administrative actions; credential revocation.
- **NFR-002 Privacy:** data minimization, configurable retention, deletion verification, redacted logs, and documented data-flow/consent.
- **NFR-003 Reliability:** backend operations are idempotent where retries are possible; agent/device reconnect is bounded and observable; no duplicate booking action on retry.
- **NFR-004 Availability:** intended 24/7 desktop availability, with agent self-health/recovery; no uptime SLA can be promised before hosting selection.
- **NFR-005 Usability:** primary operator workflows require no command-line use after installation; errors identify a safe next action.
- **NFR-006 Cost:** first deployment must have a documented free/low-cost configuration and transparent recurring-cost estimates.
- **NFR-007 Accessibility/localization:** interface language and accessibility target are OPEN; support Arabic and English if confirmed.
- **NFR-008 Compatibility:** Windows 10/11; Android minimum version and device coverage are OPEN pending relay design.

## Success criteria

- **SC-001** In acceptance tests, operators can create a single-person and multi-person request and see no cross-request applicant/session leakage.
- **SC-002** A session failure can be recovered or stopped without changing the state of another request.
- **SC-003** A verification event with one unique active binding reaches only that request; zero-binding and multi-binding cases are safely rejected and auditable.
- **SC-004** Test logs, crash reports, and audit views contain no raw OTP or unmasked passport number.
- **SC-005** All protected endpoints and device/agent operations pass role/ownership checks in the security test plan.
- **SC-006** Windows installation, startup, reconnect, update, rollback, and uninstall are documented and acceptance-tested on a clean supported machine before release.
- **SC-007** No provider-facing integration is enabled until authorization, terms, quotas, and permitted concurrency are recorded and reviewed.

## Edge cases

- Same phone number associated with multiple requests; concurrent OTPs; late or duplicate SMS; wrong device; device revoked while offline.
- Family request changes after work begins; one applicant becomes ineligible; provider rejects group size.
- Session crashes during a provider submission and the result is unknown; do not retry blindly.
- Provider challenge, queue, rate-limit notice, maintenance, timezone or daylight-saving boundary.
- Windows restarts, user signs out, disk is full, internet is unavailable, clock is skewed, update fails.
- Android permissions are revoked, background restrictions stop delivery, phone is offline, SMS contains unrelated sensitive content.
- User deletion/retention request while a request is active or an audit record must be retained.

## Constraints and dependencies

- Provider authorization, official API availability, allowed polling/concurrency, and operational terms are unknown and block any automated provider interaction.
- Android SMS access is subject to operating-system permissions and applicable distribution/policy restrictions; this must be validated before implementation.
- Hosting jurisdiction, legal basis, privacy/retention obligations, Windows signing, and notification channels are undecided.
- Same phone number can be used by multiple requests; a phone number alone is not a safe routing key.
