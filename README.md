# CyberSentinel — Antigravity Build Pack (Phases 0–8)

This pack is the consolidated implementation plan for **CyberSentinel**, an AI-powered website security intelligence, authorized vulnerability assessment, remediation and responsible-disclosure platform.

## How to use this pack in Antigravity

1. Extract this ZIP into the root of your `cybersentinel` repository (or open the extracted folder as the workspace).
2. Start by asking Antigravity to read `AGENTS.md`, `PROJECT_MASTER.md`, `ROADMAP_0-8.md`, and `CURRENT_STATUS.md`.
3. Implement **one phase at a time**. Do not ask the agent to build all phases in one pass.
4. For each phase, have Antigravity inspect the existing repository first, propose a plan, implement the smallest vertical slice, run tests, and update the status/handover files.
5. Keep this pack under version control. Treat these documents as the project's source of truth.

## Important project boundary

Website discovery is passive intelligence and does **not** grant permission to scan. Active security testing is permitted only against:
- intentionally vulnerable applications and infrastructure that the project owner controls; or
- external assets with documented, current, explicit authorization and a validated scope.

No agent, LLM, scheduler, or scanner may bypass the authorization gateway. Public security contacts or disclosure policies are not permission to test.

## Pack contents

- `AGENTS.md` — persistent instructions for Antigravity and coding agents.
- `PROJECT_MASTER.md` — product definition, goals, non-goals and confirmed decisions.
- `ROADMAP_0-8.md` — complete phase plan and dependencies.
- `ARCHITECTURE.md` — system boundaries and main data flows.
- `SECURITY_GUARDRAILS.md` — mandatory safety and operational controls.
- `TECH_STACK.md` — selected stack and staged adoption.
- `DATA_MODEL.md` — proposed core entities and invariants.
- `ACCEPTANCE_CRITERIA.md` — phase exit criteria.
- `CURRENT_STATUS.md` — project tracking template.
- `ANTIGRAVITY_START_PROMPT.md` — first prompt to give Antigravity.
- `phases/PHASE_0.md` … `phases/PHASE_8.md` — detailed phase briefs.

The original conversation described an eight-phase build (Phases 1–8). This pack adds **Phase 0: product definition and engineering readiness** so the working sequence is 0–8 without removing or renumbering the original eight implementation phases.
