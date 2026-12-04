# AI Execution Guide

This guide is for free/low-cost coding models that may have limited context. The project is currently **planning only**.

## Before work

1. Confirm the user authorized implementation and phase-0 decisions are resolved.
2. Read `AGENTS.md` and `.specify/memory/constitution.md`.
3. Read only the relevant `spec.md`, `plan.md`, data model/contract sections and one task.
4. Check current task status and dependencies. If a referenced file is missing, stop and ask.

## For one task

1. Restate task ID, requirement IDs, expected files, and acceptance checks.
2. Inspect only those files plus directly related code. Do not redesign architecture.
3. Make the smallest complete change. Do not bundle cleanup or unrelated features.
4. Add/update only the checks requested by the task; use mocks and synthetic data.
5. Run the exact documented checks and report command plus result. Never claim an unrun check passed.
6. Review the diff for secrets, personal data, log leakage, access-control gaps, and out-of-scope changes.
7. Update task status only when all acceptance criteria pass; report blockers as OPEN.

## Stop and ask when

- Provider terms or allowed interface are unclear.
- A task would read/transmit SMS outside an armed window, store OTPs, or expose passport data.
- A task requires a paid service, new permission, new dependency, architecture change, or live provider interaction not already approved.
- Requirements conflict, a security check fails, or acceptance criteria cannot be demonstrated.

## Prohibited shortcuts

Do not invent endpoints or provider page behavior. Do not bypass CAPTCHA, anti-bot controls, queues, quotas or rate limits; spoof fingerprints; rotate IPs to evade restrictions; or use live personal data in tests. Do not put credentials in source/config/logs. Do not mark tasks complete because code was generated; completion requires observed checks.
