# Lean-plan agent instructions

This folder is authoritative for the VisaFG lean plan. It is documentation-only until the user explicitly authorizes implementation and the open decisions in `README.md` are resolved.

Before any implementation task, read this file, `spec.md`, `plan.md`, and `tasks.md`. Select one task ID and stop at that task’s acceptance test. During planning, edit planning documents only.

Do not infer provider, legal, hosting, Android-policy, Telegram, or data-retention facts. Record unresolved matters as `TODO(decision): ...` and ask the owner. Preserve the technical decisions in the plan; propose changes as written decisions before editing the architecture.

Provider interaction is limited to an authorized, visible, human-directed workflow. Never add CAPTCHA or anti-bot bypass, fingerprint spoofing, user-agent rotation, IP/proxy rotation, proxy pools, account/session multiplication, or unauthorized scraping. Stop at a provider challenge, block, rate limit, or uncertain result and notify the owner.

Never submit, confirm, or pay for an appointment. The human must press the final Confirm button. Never commit secrets or personal data; mask OTPs, passwords, tokens, passport numbers, cookies, and SMS bodies in logs and fixtures.

All checks use synthetic data and the local mock page. Report observed checks exactly; do not claim live-provider access, deployment, or success that was not observed.
