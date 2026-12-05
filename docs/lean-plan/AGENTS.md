# Lean-plan agent instructions

This folder is authoritative for the VisaFG hybrid project plan. It is documentation-only until the user explicitly authorizes implementation and the applicable technical decisions in `decisions.md` are reviewed.

The current specification gate is recorded in `SPECIFICATION_REVIEW.md`. A `READY FOR APPROVAL` result still requires explicit user approval before implementation.

Implementation was authorized by the owner on 2026-12-05. Work `tasks.md` one `T*` task at a time, record the technical default for each open decision in `decisions.md` before relying on it, and stop at that task's acceptance test.

Before any implementation task, read this file, `spec.md`, `plan.md`, and `tasks.md`. Select one task ID and stop at that task’s acceptance test. During planning, edit planning documents only.

Do not infer facts beyond [`decisions.md`](decisions.md). Preserve resolved decisions in the plan; propose any new architecture or provider assumption as a written decision before editing requirements or design.

The current product shape is Windows Desktop Agent + Central Backend + consent-based Android SMS Application. Do not revert it to a local-only/no-server design without an explicit decision change.

The MVP verification path is Android SMS Application → HTTPS Gateway/Webhook → Central Backend → authenticated outbound HTTPS polling by the Windows Agent → matching request Browser Session. Windows 11 is the desktop baseline; the Gateway should remain lightweight and low-cost.

The client has confirmed that the intended use and operating method are authorized within the project scope. Respect actual site limits; never rotate identity/network settings to evade controls, and never claim capabilities beyond the selected integration surface. Stop at CAPTCHA, challenge, block, or rate limit; mark `needs_manual`, and notify the owner.

Never perform the provider's final appointment action on behalf of the client. The client performs any final provider action manually. The product has no payment capability. Never commit secrets or personal data; mask OTPs, passwords, tokens, passport numbers, cookies, and SMS bodies in logs and fixtures.

Notification channel, Android SDK/permissions/distribution, and transport are open decisions. Do not treat prior values as requirements. Timezone and retention are also open unless confirmed by the owner.

All checks use synthetic data and a local mock page until an approved live test environment exists. Report observed checks exactly; do not claim live-provider access, deployment, or success that was not observed.
