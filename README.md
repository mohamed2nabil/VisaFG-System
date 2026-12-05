# VisaFG Appointment Coordination System

This folder contains the approved planning baseline for a system that coordinates visa appointment requests. It is **documentation only**: no application code, runtime, or Git repository has been created.

## Current plan

The current plan is the lean, local-first plan in [`docs/lean-plan/`](docs/lean-plan/). Read its [`AGENTS.md`](docs/lean-plan/AGENTS.md), then `spec.md`, `plan.md`, and `tasks.md`. It is documentation only; no application code is authorized yet.

## Superseded

The former enterprise platform plan in [`specs/001-visa-appointment-platform/`](specs/001-visa-appointment-platform/) is superseded. It is preserved for history and must not be used as the implementation queue.

## Start here

1. Read [`AGENTS.md`](AGENTS.md) for constraints applying to every coding assistant.
2. Read [the constitution](.specify/memory/constitution.md).
3. Read the [lean product specification](docs/lean-plan/spec.md), then [lean architecture plan](docs/lean-plan/plan.md).
4. Use the [lean tasks](docs/lean-plan/tasks.md) as the implementation queue only after the open decisions are resolved.
5. Use the old platform files only as superseded historical context.

## Spec Kit workflow

The source repository `dceoy/speckit-agent-skills` documents this sequence: Constitution → Specify (or Baseline for an existing codebase) → optional Clarify → Plan → Tasks → optional Analyze → Implement. Checklist and Converge are optional quality/reconciliation utilities. This project has no existing codebase to baseline. When a compatible Spec Kit runtime is installed, initialize its project structure first; do not overwrite these authored planning documents blindly.

## Historical scope

The former plan described a Windows desktop agent, backend, Android SMS relay, isolated browser sessions, and an operator dashboard. It is not the current direction.

## Planning status

The lean plan is documentation only. No implementation may start until its open `TODO(decision)` items are resolved and the owner explicitly asks to begin.
