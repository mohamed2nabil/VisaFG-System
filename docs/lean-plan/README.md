# VisaFG Project Plan

This folder is the authoritative planning package for the VisaFG hybrid system. It is documentation-only until the user approves the specification/plan.

## Reading order for every AI agent

1. `AGENTS.md`
2. `constitution.md`
3. `spec.md`
4. `plan.md`
5. `decisions.md`
6. `database.md`
7. `contracts/api-contracts.md`
8. `testing.md`
9. `tasks.md` — then select exactly one task ID.
10. `SPECIFICATION_REVIEW.md` for the current specification gate result.

The old `specs/001-visa-appointment-platform/` and `specs/visafg-*.txt` files are preserved source/history and are not the current implementation queue.

## Non-negotiable boundaries

- The client has confirmed that the intended use and operating method are authorized within the project scope; the system must still respect actual site limits and stop safely at challenges or restrictions.
- No CAPTCHA/anti-bot/queue/rate-limit bypass, identity spoofing, IP/proxy rotation for evasion, unauthorized scraping, or automatic final confirmation/payment.
- Phone-owner consent is required for Android relay; raw SMS/OTP is not durable application data.
- Use synthetic data and a local mock for checks until an approved provider test environment exists.
- Do not add application code, dependencies, secrets, or deployment during planning.

## Methodology reference

The planning workflow was checked against the actual `dceoy/speckit-agent-skills` repository. Its current README describes shared skills under `skills/`, integration-specific generated layouts, and the command `specify init --here --integration <integration>`. The relevant documented workflow concepts are constitution, specify, plan, tasks, and analyze; this project adopts the artifact discipline and cross-document review ideas without inventing commands or requiring Spec Kit installation.
