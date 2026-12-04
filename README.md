# VisaFG Appointment Coordination System

This folder contains the approved planning baseline for a system that coordinates visa appointment requests. It is **documentation only**: no application code, runtime, or Git repository has been created.

## Start here

1. Read [`AGENTS.md`](AGENTS.md) for constraints applying to every coding assistant.
2. Read [the constitution](.specify/memory/constitution.md).
3. Read [the product specification](specs/001-visa-appointment-platform/spec.md), then [architecture plan](specs/001-visa-appointment-platform/plan.md).
4. Use [tasks](specs/001-visa-appointment-platform/tasks.md) as the only implementation queue after open decisions are resolved.
5. Run the documented Spec Kit `analyze` and checklist reviews before implementation.

## Spec Kit workflow

The source repository `dceoy/speckit-agent-skills` documents this sequence: Constitution → Specify (or Baseline for an existing codebase) → optional Clarify → Plan → Tasks → optional Analyze → Implement. Checklist and Converge are optional quality/reconciliation utilities. This project has no existing codebase to baseline. When a compatible Spec Kit runtime is installed, initialize its project structure first; do not overwrite these authored planning documents blindly.

## Current scope

Plan a Windows 10/11 desktop agent intended to run continuously, a backend service, an Android SMS relay installed on participating phones, isolated per-booking browser sessions, and an operator dashboard. Appointment-provider interaction is gated on documented authorization and supported interfaces. See the spec and decision register for unresolved items.

## Planning status

Planning baseline drafted 2026-12-04. No implementation may start until P0 decisions in `specs/001-visa-appointment-platform/research.md` are resolved and `tasks.md` is explicitly approved as ready.
