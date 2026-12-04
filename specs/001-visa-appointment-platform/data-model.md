# Data Model

Proposed logical model, not a migration. Final attributes depend on provider and privacy decisions. Store UTC instants; store user/provider timezone explicitly for date preferences. Use opaque UUID/ULID identifiers; never expose sequential database IDs publicly.

## Entities

### User

- `id` UUID, primary key.
- `email` normalized, unique; `display_name`.
- `role` enum: `admin`, `operator`.
- `status` enum: `invited`, `active`, `suspended`, `deleted`.
- MFA/identity-provider subject; do not store password if managed identity is selected.
- `created_at`, `updated_at`, `last_login_at`.

### Applicant

- `id` UUID.
- `created_by_user_id` and timestamps.
- Minimal identifying attributes required by confirmed provider; initially placeholders for `full_name`, `date_of_birth`, `passport_number` (encrypted/tokenized), `passport_expiry`, `nationality`, and contact details. Requiredness is OPEN until D-005.
- `status`: `active`, `archived`, `deletion_pending`.
- Sensitive values separately encrypted; ordinary API response returns masked values only.

### BookingRequest

- `id` UUID; `created_by_user_id`; `assigned_to_user_id` nullable.
- `status` enum proposal: `draft`, `ready_for_review`, `waiting_for_preference`, `ready_for_manual_action`, `monitoring_authorized`, `verification_pending`, `provider_action_required`, `submission_unknown`, `completed`, `cancelled`, `failed`.
- `provider_key` nullable until provider confirmed; `provider_reference` encrypted/redacted.
- `appointment_preference_mode`: `any_available`, `specific_date`, `date_range`.
- `requested_date`, `range_start`, `range_end`, `timezone` with mode-specific checks.
- `phone_number_ref` points to a controlled contact reference; raw number masked in ordinary views. One phone number may link to multiple requests.
- `version` integer for optimistic concurrency; `created_at`, `updated_at`, `closed_at`.

### BookingApplicant

- Join entity: `booking_request_id`, `applicant_id`, `relationship_label` optional, `created_at`.
- Unique constraint on request/applicant pair; provider-specific group-size limits remain configuration once confirmed.

### Device

- `id` UUID; `owner_user_id`; `kind`: `windows_agent` or `android_sms_relay`.
- `display_name`, `platform_version`, `app_version`, `status`: `pending`, `active`, `paused`, `revoked`.
- `public_key` or credential reference; no reusable enrollment secret stored in plaintext.
- `last_seen_at`, `created_at`, `revoked_at`.

### PhoneContact

- `id` UUID; encrypted phone number; normalized HMAC/index for dedup without plaintext search.
- `owner_user_id`, consent/source metadata and timestamps.
- Many booking requests may reference it. Number alone never determines routing.

### VerificationWindow

- `id` UUID; `booking_request_id`; `device_id`; `phone_contact_id`.
- `status`: `armed`, `received`, `expired`, `cancelled`, `ambiguous`, `consumed`.
- `armed_by_user_id`, `armed_at`, `expires_at`; only one active window per device/phone unless clarified.
- Stores no OTP after the short processing window; event reference/digest only.

### VerificationEvent

- `id` UUID; `device_id`; `client_event_id` unique for idempotency; `received_at`.
- `window_id` nullable; `routing_status`: `routed`, `rejected_unarmed`, `ambiguous`, `duplicate`, `expired`.
- OTP/content kept in memory or encrypted short-lived queue only; excluded from routine database/audit/logs. Persist a redacted reason and non-reversible event digest only.

### BrowserSession

- `id` UUID; unique `booking_request_id` for active session; `agent_device_id`.
- `status`: `stopped`, `starting`, `running`, `waiting_for_user`, `paused`, `failed`.
- isolated local profile reference; never sync cookies/tokens to backend.
- `started_at`, `heartbeat_at`, `stopped_at`, sanitized `last_error_code`.

### AuditEvent

- `id` UUID; `actor_type/id`; action; target type/id; booking scope; timestamp; result; redacted metadata.
- No passport values, message bodies, OTPs, access tokens, cookies, or secrets.

### Notification

- `id` UUID; recipient; event type; scope; redacted payload; status; retry count; timestamps.

## Relationships and invariants

- User 1—many Applicants/BookingRequests/Devices/AuditEvents.
- BookingRequest many—many Applicants through BookingApplicant.
- PhoneContact can be referenced by many requests; an armed VerificationWindow provides the request-specific binding.
- BookingRequest has zero or one active BrowserSession; unique partial index enforces it.
- Every write is scoped by server-side user role and assignment. Client-supplied IDs do not establish authorization.
- State transitions are explicit and append an audit event in the same transaction.
- Deletion follows retention rules; audit events retain only the minimum redacted evidence allowed by policy.
