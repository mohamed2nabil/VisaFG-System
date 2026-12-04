# Developer and Operator Setup Plan

Planning only: exact commands and versions are intentionally pending technology ADRs (T002). Do not install project runtimes or run application code from this document yet.

## Developer workstation (Windows 10/11)

1. Install Git and the pinned runtime/toolchain selected in T002.
2. Install the approved backend database/runtime and Android Studio/SDK only if the assigned task needs them.
3. Copy the synthetic `.env.example`; never put real credentials or personal data in it.
4. Start the local database and mock provider from documented, pinned setup steps.
5. Apply migrations, load synthetic fixtures, and run the task's targeted checks.
6. Run format, lint, unit/integration tests, contract validation, dependency/license and secret scans before submitting a task.
7. Keep real provider accounts, live SMS, passports, and OTPs out of local development.

## Windows desktop agent install plan

1. Download a release through the approved distribution channel and verify publisher/signature/hash.
2. Install per-user by default; review permissions and local storage location.
3. Sign in/enroll the device using an expiring one-time challenge; store credentials in Windows Credential Manager or approved OS secret storage.
4. Confirm backend connection and health. Enable Windows startup only with user opt-in.
5. Start a request session only after assignment and policy checks; inspect per-request status and stop it independently.
6. To recover: review redacted error, reconnect network, restart only affected session/agent, and escalate uncertain provider results instead of retrying.
7. Update only signed releases; retain rollback instructions. Uninstall must explain whether local profiles/logs are removed and provide a secure cleanup path.

## Android relay enrollment plan

1. Install only from an approved distribution channel and verify app publisher.
2. Read consent and SMS-data explanation; enroll with a single-use expiring challenge.
3. Confirm owner, phone association, permission state, last-seen status, and pause/revoke controls.
4. Keep relay paused except during an operator-armed verification window. Never forward the general inbox.
5. Revoke a lost/replaced phone from the backend; credential revocation must take effect on reconnect.

## Backend deployment checklist

1. Select hosting region/provider, domain, budget, identity, and recovery owner.
2. Provision TLS, managed secrets, encrypted database/storage, least-privilege service accounts, backups, logging redaction, monitoring and alerting.
3. Deploy a versioned release with migration/rollback plan; run readiness checks.
4. Restore a backup in a separate environment before pilot; verify retention/deletion behavior.
5. Enroll one Windows agent and one Android device with synthetic requests first.
6. Enable real-data pilot only after security/privacy approval and provider-policy gate.

## Support and incident response

Document in the release runbook: owner contact, device revocation, account lockout, suspected data exposure, backend rollback, backup restore, session stop, SMS relay pause, and provider escalation path. Never ask users to send OTPs, passwords, or passport scans through support chat.
