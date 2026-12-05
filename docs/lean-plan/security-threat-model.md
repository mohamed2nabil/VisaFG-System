# Security Threat Model

Status: implementation baseline (2026-12-05). Trust boundaries follow `plan.md` §5.

## Assets

Applicant identity and passport numbers, phone numbers, owner password, session/agent/device tokens, OTP values, provider cookies, audit history.

## Boundaries, threats, controls

| Boundary | Main threats | Controls | Evidence |
|---|---|---|---|
| Dashboard → API | Credential stuffing, session theft, CSRF, IDOR, secret leakage in responses/logs | scrypt password hash, HttpOnly SameSite=Strict cookie, hashed session tokens with expiry, scope check on every route, rate limit on login, responses carry only masked passport/phone, correlation-ID log scrubbing | T4.3, T4.4, T9.2 |
| Android → Gateway | Spoofed device, replay, wrong context, OTP retention, bulk SMS exfiltration | device token hash, single-use enrollment, armed-window + phone/request match, idempotency key, sender and code policy, OTP kept only in the volatile store, rejected content never stored | T6.2–T6.4 |
| Agent → Backend | Rogue agent, stolen token, duplicate lease, tampered results | enrollment code, agent scope limited to its own tasks, atomic lease claims, revocation | T5.1–T5.3, T7.1 |
| Agent → Provider | Accidental final action, evasion, cross-request data mix | final control never activated, no identity-altering launch flags, one persistent profile per request, stop conditions | T8.1–T8.4 |
| Agent local storage | Token theft, profile leakage | DPAPI-protected identity file, OS default profile permissions, no applicant cache on disk | T5.1 (Windows path unverified on the build machine) |
| Database at rest | File theft exposing passport/phone numbers | AES-GCM field encryption under an environment key, masked display | T4.4 |
| Backend host | Plaintext traffic, exposed secrets | TLS at Caddy or Uvicorn, secrets only from environment, no secrets in source control | deployment docs; not executed here |

## Hard invariants (tested)

- No route stores or logs a raw SMS body or OTP.
- No route returns an unmasked passport number or token.
- A revoked agent or device is rejected on its next call.
- A session profile is never reused by another request.

## Open

Hosting hardening, MFA for the owner, backup encryption key management, and the legal basis are `OPEN` (D-020, D-021, D-028).
