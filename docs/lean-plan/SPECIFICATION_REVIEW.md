# VisaFG Specification Review

**Review date:** 2026-12-05

**Result:** `READY FOR APPROVAL — IMPLEMENTATION NOT AUTHORIZED`

## 1. Final requirements summary

The product is a low-cost hybrid coordination system for VisaFG appointment requests consisting of a Windows Desktop Agent, Central Backend, Web Dashboard, and consent-based Android SMS Application.

The central population is not limited to five people. It supports many family members and acquaintances, including a planning scenario of approximately 20 children plus spouses, siblings, and other relatives. The five-person constraint applies only inside each Booking Request.

The client may create one-person requests, 2–5-person requests, many independent requests, or any mixture. For example, 21 people may become 21 one-person requests, or groups such as `5+5+5+5+1`. Grouping is an optional organizational workflow, not a booking requirement.

Every Booking Request is independent, centrally visible, separately stateful, and assigned its own browser session/profile. Multiple requests may run in parallel up to a configurable limit based on device capacity and actual site operating limits.

The client confirmed that the intended use and operating method are authorized within the project scope. The design still obeys actual site limits, stops at challenges/restrictions, and never attempts evasion or performs the provider's final action. The product has no payment or money-collection capability.

The MVP verification path is fixed: Android SMS Application → HTTPS Gateway/Webhook → Central Backend validation and short-lived delivery → authenticated outbound HTTPS polling by the Windows 11 Agent → matching Browser Session. The client laptop does not require a public inbound port.

## 2. What was changed

- Changed `spec.md` status from blocked review to `READY FOR APPROVAL — IMPLEMENTATION NOT AUTHORIZED`.
- Added explicit one-person requests, 2–5-person requests, arbitrary many independent requests, and mixed request layouts.
- Removed the implication that people must be grouped to create requests.
- Separated the number of people in one request from the number of requests managed by the system.
- Added configurable parallel execution with per-request Browser Session isolation.
- Fixed the practical MVP SMS path as Android HTTPS Webhook to lightweight Gateway, then outbound delivery to Windows Agent.
- Fixed Windows 11 as the desktop baseline and broad ordinary-Android compatibility as the mobile target.
- Clarified that the Gateway is a lightweight relay and does not require an expensive dedicated server.
- Fixed outbound HTTPS polling as the MVP delivery method from the Gateway to the Windows Agent.
- Recorded the client's authorization confirmation as resolved decision `D-009`.
- Removed provider-policy/API verification from the P0 blocker list while preserving stop conditions and no-evasion rules.
- Updated the data model, API outline, technical plan, agent instructions, testing scenarios, and review result for the new operating model.
- Kept only genuine technical/design choices open; none changes the confirmed product scope.

## 3. Resolved decisions

The following are resolved in `decisions.md`:

- `D-001`: Hybrid product shape.
- `D-002`: 1–5 applicants per Booking Request.
- `D-003`: Independent request data/state/history/session.
- `D-004`: Large central population.
- `D-005`: Grouping is optional; one-person requests are valid.
- `D-006`: Central management and parallel operation of many requests.
- `D-007`: Configurable parallel-session limit based on capacity and site limits.
- `D-008`: No payment or financial module.
- `D-009`: Client-confirmed authorized operating scope.
- `D-010`: Client performs any final provider action manually.
- `D-011`: This task closes Specification only; implementation remains unauthorized.
- `D-012`: Android HTTPS Webhook/Gateway to outbound Windows Agent delivery.
- `D-013`: Windows 11 baseline and broad Android compatibility target.
- `D-014`: Low-cost lightweight Gateway hosting intent.
- `D-015`: Authenticated outbound HTTPS polling from Windows Agent; no inbound laptop port or WebSocket is required.

## 4. Remaining genuine decisions

These are implementation/design choices that can be handled after specification approval:

- Backend hosting, region, backup, disaster recovery, and cost ceiling.
- Authentication, agent/device enrollment, revocation, MFA, and secret storage.
- Backend database/local cache, encryption, migration, retention, deletion, export, and data residency.
- Exact technical provider integration surface; no official API is assumed, but this is no longer a product-authorization blocker.
- Exact Android API level, permissions, distribution, background behavior, and transport hardening within the broad compatibility target.
- Notification channel, recipients, language, escalation, and retention.
- Initial parallel-session default, resource thresholds, queue fairness, and backoff values.
- Supported Windows versions, signing, update/rollback, distribution, and support model.
- Privacy/legal operational details such as data controller, legal basis, notices, and deletion procedure.

## 5. Consistency review

| Area | Result | Evidence |
|---|---|---|
| Product shape | PASS | `spec.md` Sections 2–4; `decisions.md` D-001 |
| No-payment scope | PASS | `spec.md` Sections 1/5/11; API contract; tests; D-008 |
| Large population | PASS | `spec.md` FR-001–FR-008 and US-001/US-002; `database.md` |
| One-person requests | PASS | `spec.md` FR-004/FR-005 and US-002; tests |
| Mixed request layouts | PASS | `spec.md` US-002; `decisions.md` D-005 |
| Independent requests | PASS | `spec.md` FR-009–FR-015 and US-003 |
| Parallel execution | PASS | `spec.md` FR-023; plan scheduler; tests; D-006/D-007 |
| Browser isolation | PASS | `spec.md` FR-021/FR-022 and US-004 |
| OTP/SMS privacy | PASS | `spec.md` FR-025–FR-029 and US-006; `database.md`; `testing.md` |
| Android → Gateway → Windows delivery | PASS | `spec.md` MVP verification flow and FR-034–FR-036; API contract; tests; D-012 |
| Lifecycle/retry/failure | PASS | `spec.md` FR-011/FR-012/FR-015 and Section 9 |
| Provider boundary | PASS | `spec.md` Sections 3/6/11; `AGENTS.md`; D-009/D-010 |
| Cross-document terminology | PASS | Plan, database, API outline, tests, and review use people/batch/request/session consistently |
| Specification readiness | PASS | No product-scope blocker remains; technical choices are explicitly deferred |

## 6. Acceptance criteria for closing Specification

- The client confirms that one-person, 2–5-person, many-request, mixed-layout, and optional-grouping behavior is correct.
- The client confirms that parallel operation is required and that its numeric limit is an implementation configuration, not a product restriction.
- The client confirms the no-payment scope.
- The client confirms the authorized operating-scope statement and the no-evasion/manual-final-action boundaries.
- The document set has no contradiction between request size, request count, concurrency, or session isolation.
- No application code, infrastructure, deployment, or repository publication was created.

All criteria above are satisfied by this documentation update. The Specification is therefore **READY FOR APPROVAL**. Explicit approval is still required before implementation or execution tasks begin.

**Approval (2026-12-05):** the owner approved implementation. Technical defaults for D-020–D-028 and the new decisions D-029–D-034 are recorded in `decisions.md`.
