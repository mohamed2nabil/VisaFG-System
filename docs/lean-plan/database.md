# Database Design — Planning Contract

Status: proposed; exact engine, hosting, encryption, and retention are OPEN.

## Entities

- `operator`: owner identity, authorization scope, status.
- `person`: central master record for a family member/acquaintance; protected identity fields and relationship metadata. No total-population cap of five.
- `applicant`: request membership for one person, including request-specific role/relationship and protected fields.
- `request_batch`: a client-visible grouping operation for a selected population and its grouping policy.
- `request_batch_member`: links a batch to its source people and resulting booking request, preserving order and membership.
- `booking_request`: independent provider-shaped request, center/city, date preference, status, phone reference, assigned agent, and optional parent batch.
- `applicant_document`: document metadata/checklist, not arbitrary file blobs by default.
- `phone_contact`: protected phone reference and consent/ownership status.
- `agent`: enrolled Windows installation, capabilities, heartbeat, revocation state.
- `browser_session`: request-scoped profile reference, agent, lease, state, cleanup marker.
- `task`: durable work item, request/agent scope, state, lease, idempotency key, retry metadata.
- `availability_sighting`: normalized slot key, request match, observed time, source context, notification state.
- `android_device`: enrolled device, owner consent, token hash/reference, status, last seen, revocation time.
- `verification_window`: explicitly armed request/device window with expiry and purpose.
- `verification_event_redacted`: accepted/rejected outcome metadata, device, request/window, idempotency key, redacted reason; never raw SMS/OTP.
- `notification`: redacted notification intent and delivery state.
- `audit_event`: actor/source, action, object, outcome, correlation ID, timestamp, redacted metadata.
- `outbox_message`: durable delivery intent for retryable backend integrations.

## Relationships and invariants

- The central `person` registry has no product-level total-count limit of five.
- One `booking_request` has 1–5 `applicant` memberships; a sixth is rejected.
- A `person` may be linked to multiple requests only through explicit membership records; master data is not silently duplicated or overwritten.
- A `request_batch` may produce multiple linked booking requests; every source person appears exactly once in the selected grouping result unless the client explicitly changes the selection.
- A browser session belongs to exactly one request and one agent at a time.
- A task has one idempotency key and cannot be concurrently owned by two valid leases.
- An Android device is inactive until consent and enrollment succeed; revocation invalidates future events.
- A verification event is accepted only for an active window and valid device/request relationship.
- Sighting uniqueness is based on a normalized slot key plus request/provider context.
- Raw SMS, OTP, passport numbers, cookies, access tokens, and provider credentials are not ordinary durable entities.
- Timestamps use a single agreed storage convention; display/scheduling timezone is an OPEN decision until confirmed.

## Data lifecycle questions

Retention, deletion, export, backup encryption, data residency, and legal basis are tracked as D-019. Do not implement defaults as policy without resolving that decision.
