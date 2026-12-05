# Instructions for AI coding agents

## Current phase

Implementation was authorized by the owner on 2026-12-05; the P0 decisions are resolved and the technical defaults are recorded in `docs/lean-plan/decisions.md`. Application code may be created, one task ID at a time. Deployment, repository publication, live-provider access, and paid services are still not authorized.

## Current source of truth

The enterprise platform plan under `specs/001-visa-appointment-platform/` is superseded. For current work, read `docs/lean-plan/AGENTS.md`, then `docs/lean-plan/spec.md`, `docs/lean-plan/plan.md`, and `docs/lean-plan/tasks.md`. The lean plan is the only implementation queue.

## Read before each task

Read, in order: this file; `docs/lean-plan/AGENTS.md`; `docs/lean-plan/spec.md`; `docs/lean-plan/plan.md`; then the one assigned task in `docs/lean-plan/tasks.md`. If `.specify/memory/constitution.md` is restored, read it after this file. For implementation, select one task ID and stop at its acceptance criteria.

## Low-cost model operating rules

- Do not infer missing product, legal, provider, or hosting facts. Mark a question `OPEN` and ask the user.
- Before editing, state the task ID, files expected to change, and acceptance checks. Keep each change narrow and independently reviewable.
- Preserve existing decisions. Propose architecture changes as a written decision first; do not silently redesign.
- Keep changes traceable to FR/SC IDs and task IDs. Update task status only after its acceptance criteria are met.
- Never claim tests, builds, provider access, or deployment succeeded unless actually run and observed.
- Do not add dependencies, paid services, or secrets without documenting the reason and a low-cost option.
- Never put personal data, passports, SMS contents, OTPs, tokens, or credentials in source control, screenshots, fixtures, or ordinary logs.
- If a task is ambiguous, security-sensitive, or conflicts with a constitution principle, stop and ask rather than guess.

## Provider and automation boundary

Do not create browser automation or networking features to evade appointment-provider controls. CAPTCHA/anti-bot/queue/rate-limit bypass, fingerprint spoofing, IP rotation/proxy rotation to evade restrictions, account/session multiplication to increase access, and unauthorized scraping are prohibited. Per-booking session isolation is permitted only for data separation, correctness, and user-visible operation through a provider-authorized interface. Prefer an official API or documented permitted workflow; otherwise use human-directed/manual steps and stop at provider challenges. Respect published terms, quotas, and user confirmation requirements.

## Quality gate

For any implementation task, add/update tests only as scoped by the task, run the stated checks, report exact results, and do not proceed to dependent tasks when a check fails.
