# Security and Privacy Release Checklist

- [ ] Provider terms, authorized interfaces, allowed actions, quotas and concurrency are evidenced.
- [ ] Data inventory, legal basis/consent, jurisdiction and retention are approved.
- [ ] Threat model covers account/device compromise, OTP misrouting, session leakage, update path and backups.
- [ ] MFA, least privilege, booking ownership and admin recovery are enforced server-side.
- [ ] Windows/Android device enrollment is expiring, single-use, revocable and auditable.
- [ ] Network uses TLS; sensitive data is encrypted at rest with managed/OS-backed keys.
- [ ] Secrets, cookies, passport values and OTPs are excluded from source, ordinary logs, telemetry and crash reports.
- [ ] OTP/message processing is narrowly armed, time-bounded, idempotent and rejects ambiguity.
- [ ] Retention, deletion, export, backup expiry and restore procedures are tested.
- [ ] Dependencies/licenses, secret scanning, static analysis and authorization tests pass.
- [ ] Installer and update packages are signed/verified; rollback and revocation are documented.
- [ ] No CAPTCHA/anti-bot/queue/rate-limit bypass, fingerprint spoofing, or evasive IP rotation exists.
- [ ] Incident response, provider escalation, device revocation and user support runbooks are ready.
