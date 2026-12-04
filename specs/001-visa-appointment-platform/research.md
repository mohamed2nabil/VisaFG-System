# Research and Decision Register

This file records what is known, what was assumed for planning, and what must be answered before dependent implementation. Do not treat unresolved entries as permission to guess.

## Source review

Inspected `dceoy/speckit-agent-skills` README, VERSION.md, and the shared `speckit-constitution`, `speckit-specify`, `speckit-plan`, `speckit-tasks`, and `speckit-analyze` skills from the repository's current main branch on 2026-12-04. Its README reports Spec Kit 1.4.4 and documents Constitution → Specify/Baseline → optional Clarify → Plan → Tasks → optional Analyze → Implement. Checklist, Converge, and Tasks-to-Issues are optional utilities. The repository recommends initializing a target project with `specify init --here --integration <integration>` and treats generated runtime files as versioned integration output. This planning folder is authored documentation; no Spec Kit runtime was initialized here.

## Confirmed from user conversation

- Product name: VisaFG appointment coordination system (working name).
- User's Windows computer is expected to run continuously; Windows 10/11 and an EXE were previously accepted.
- A distinct browser session is desired per booking, including examples of 1, 3, and 5 applicants.
- Android phones are available and the relay app is expected on participating devices.
- The same phone number may be used for more than one request.
- Client can choose any available appointment or a specified date.
- User currently asks for plan/specification files only; no application implementation.
- Do not create or modify GitHub repository without separate request.
- Provider-control evasion is explicitly out of scope; session isolation is for correctness/data separation only.

## Planning assumptions (must be confirmed)

- First users are internal administrators and operators; there is no self-service customer account in the first release.
- An operator confirms provider actions; a provider-facing integration remains disabled until allowed method is documented.
- A single backend service with a relational database is adequate for an initial release; split services only when a concrete need is evidenced.
- Mobile relay sends an explicitly armed verification event, not a general inbox mirror.

## P0 decisions blocking implementation

| ID | Question | Why it matters | Safe default until resolved |
|---|---|---|---|
| D-001 | Which exact visa provider/site and country/region are in scope? | Determines terms, supported flow, fields, quotas, and legal context. | No provider integration. |
| D-002 | Is there a documented official API or written authorization for automation? What actions are permitted? | Determines whether any automation can be implemented. | Manual-assist only; pause at provider. |
| D-003 | Where will the backend/database be hosted and in which jurisdiction? | Data residency, cost, backups, connectivity to Windows/Android. | No real personal data. |
| D-004 | How many operators/devices/active requests are expected? | Capacity, concurrency, licensing/cost and access model. | Conservative single-operator pilot. |
| D-005 | What applicant fields and documents are required by provider? | Data model and privacy minimization. | Keep schema minimal; no document upload until justified. |
| D-006 | How should multiple requests sharing one phone number be disambiguated? | Prevent OTP misrouting. | Manual operator binding per explicitly armed verification window; reject ambiguity. |
| D-007 | Which Android versions/devices and distribution method are available? | SMS permissions/background behavior and compliance. | Prototype on one owned device; relay disabled by default. |
| D-008 | Is broad SMS-reading permission acceptable, and what consent/legal review applies? | High sensitivity and platform policy constraints. | Do not read or relay SMS until reviewed and explicit consent obtained. |
| D-009 | Required interface language (Arabic/English), date locale, and accessibility target? | UI design and validation. | English technical identifiers; locale remains configurable. |
| D-010 | Desired retention periods for passports, SMS metadata, OTPs, audit records, and backups? | Privacy and deletion behavior. | No production data; OTP ephemeral; retention unresolved. |
| D-011 | Expected budget, acceptable recurring cost, domain, and notification channel? | Deployment selection. | Free/low-cost options documented, no paid service commitment. |
| D-012 | Windows edition, user account model, signing certificate availability, and auto-start preference? | Installer/update and security design. | Windows 10/11 per-user install; no unsigned auto-update in production. |
| D-013 | Should clients ever log in directly, or are all requests operator-managed? | Authentication and data-access scope. | Operator-managed MVP. |
| D-014 | Are there provider limits on parallel sessions, request cadence, or account usage? | Concurrent operation may violate terms. | One active provider interaction at a time until confirmed. |

## Options requiring evidence before selection

- **Backend:** compare a single modular API service and managed/free-tier hosting options against jurisdiction, backup, secret management, uptime, and cost. Do not select a vendor solely because a free tier exists.
- **Database:** evaluate PostgreSQL for managed deployment or SQLite only for local prototypes. Production multi-device use requires a supported backup/restore and migration strategy.
- **Desktop:** compare a maintainable Windows desktop shell and browser automation/accessibility approach only after the permitted provider workflow is known. Packaging choice must support signed updates and rollback.
- **Android relay:** first verify OS and app-store policies. If unrestricted SMS access is unavailable or inappropriate, evaluate notification forwarding, manual OTP entry, or a user-confirmed local relay flow.
- **Authentication:** compare managed identity with a small self-hosted option using MFA, device enrollment, revocation, and recovery requirements.
