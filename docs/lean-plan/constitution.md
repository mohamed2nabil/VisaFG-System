# VisaFG Project Constitution

Version: 0.1.0-draft
Status: proposed; user approval required.

## Principles

1. **Human control at provider boundaries.** The system may monitor or prepare only within an approved, documented workflow. It must stop before any provider final action and at CAPTCHA, challenge, block, rate limit, or uncertainty. The product has no payment capability.
2. **No evasion.** No unauthorized scraping, CAPTCHA/anti-bot/queue/rate-limit bypass, identity spoofing, IP/proxy rotation for evasion, or session multiplication to evade limits.
3. **Data minimization and consent.** Collect only data needed for an approved request; require explicit phone-owner consent; never retain raw SMS/OTP in ordinary durable data.
4. **Isolation by default.** Requests, applicants, browser sessions, agents, devices, and credentials have explicit boundaries and scopes.
5. **Evidence before assumption.** Provider, legal, hosting, platform, and technical facts are marked OPEN until verified. Suggestions are not requirements.
6. **Small, traceable delivery.** Every implementation task maps to requirements, a contract, tests, and observable acceptance criteria.
7. **Safe recovery.** Retries, restarts, duplicate delivery, and partial failure must converge without duplicate booking actions or hidden state.

## Governance

- `AGENTS.md` controls agent behavior; `spec.md` controls product behavior; `plan.md` controls architecture; `tasks.md` controls execution order; `decisions.md` controls unresolved/resolved assumptions.
- Amendments require a decision-register entry with rationale, affected files, and acceptance evidence.
- No implementation begins before explicit user approval and review of the technical decisions required by the selected task.
- Planning checks use synthetic data and local mocks. Observed results must be reported exactly.
