# API Contracts — Planning Outline

Status: outline only. This is not an implementation-ready provider API contract.

## Contract rules

- Version public APIs (`/api/v1` or an approved equivalent).
- Authenticate every non-health operation; use separate scopes for dashboard, Windows Agent, and Android device.
- Require idempotency keys for retried creates/events.
- Return stable machine-readable error codes and safe human messages.
- Include correlation ID; never include OTP, raw SMS, passport number, token, cookie, or credential in responses/logs.
- Enforce request/device/agent authorization at the backend, not only in the UI.
- The Android relay sends an eligible verification event to the Gateway/Webhook by HTTPS POST; the endpoint returns an acknowledgement and never returns raw event content in ordinary logs.
- The Windows Agent receives an accepted event through authenticated outbound HTTPS polling and binds it to one request/session before use.

## Resource outline

| Resource | Purpose | Main actions |
|---|---|---|
| `/people` | Central population registry | create, list, read, update, archive, search |
| `/request-batches` | Preview and create linked groups | preview, validate, create, inspect, cancel |
| `/requests` | Booking request lifecycle | create, list, read, update, pause, resume, cancel |
| `/requests/{id}/applicants` | Applicant data | add, update, remove, validate |
| `/tasks` | Durable work | lease, heartbeat, result, cancel, retry |
| `/agents` | Windows enrollment/health | enroll, heartbeat, revoke, capabilities |
| `/android-devices` | Device consent/enrollment | enroll, status, revoke |
| `/verification-windows` | Explicit short-lived arming | arm, disarm, expire, inspect status |
| `/verification-events` | Redacted relay events | accept, reject, inspect redacted status |
| `/gateway/sms-events` | Android HTTPS Webhook | receive, validate, acknowledge, deduplicate |
| `/availability` | Sighting/matching | list, acknowledge, inspect history |
| `/notifications` | Delivery state | list, acknowledge, retry within policy |
| `/audit-events` | Safe audit view | filtered read by authorized operator |
| `/health` | Liveness/readiness | read-only health checks |

## Representative safe errors

`AUTH_REQUIRED`, `FORBIDDEN_SCOPE`, `REQUEST_NOT_FOUND`, `INVALID_APPLICANT_COUNT`, `DEVICE_REVOKED`, `WINDOW_NOT_ACTIVE`, `REPLAY_DETECTED`, `LEASE_CONFLICT`, `MANUAL_ACTION_REQUIRED`, `PROVIDER_CHALLENGE`, `RATE_LIMITED`, `INTERNAL_RETRYABLE`.

There are intentionally no payment, checkout, invoice, wallet, refund, or money-collection resources.

## Open contract decisions

Authentication protocol, pagination, rate limits, exact payload schemas, provider adapter interface, notification provider, and parallel-session default are OPEN implementation decisions in `decisions.md`. The MVP transport is HTTPS Webhook ingestion plus authenticated outbound HTTPS polling, preserving request independence, configurable parallelism, session isolation, and provider stop conditions.
