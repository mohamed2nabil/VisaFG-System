# Lean-plan agent instructions

This folder is authoritative for the VisaFG lean plan. It is documentation-only until the user explicitly authorizes implementation and the resolved decisions in `decisions.md` are reviewed.

Before any implementation task, read this file, `spec.md`, `plan.md`, and `tasks.md`. Select one task ID and stop at that task’s acceptance test. During planning, edit planning documents only.

Do not infer facts beyond [`decisions.md`](decisions.md). Preserve the resolved technical decisions in the plan; propose any new change as a written decision before editing the architecture.

The monitor reads only the public calendar page, one city or center at a time and one HTTP request per cycle. It uses one fixed configured User-Agent and never logs in, submits a form, books, rotates identity/network settings, or claims written operator authorization. Stop at a CAPTCHA, challenge, block, or rate limit; apply the specified backoff, mark `needs_manual`, and notify the owner.

Never submit, confirm, or pay for an appointment. The human must press the final Confirm button. Never commit secrets or personal data; mask OTPs, passwords, tokens, passport numbers, cookies, and SMS bodies in logs and fixtures.

Telegram uses only `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` from `.env`; Android relay is minSdk 26/targetSdk 34, sideload-only, `RECEIVE_SMS` only, and LAN-only. Timezone is Africa/Cairo for scheduling/display and UTC for stored timestamps.

All checks use synthetic data and the local mock page. Report observed checks exactly; do not claim live-provider access, deployment, or success that was not observed.
