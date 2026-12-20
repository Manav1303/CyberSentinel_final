# Current Status

**Project:** CyberSentinel  
**Working sequence:** Phases 0–8  
**Current phase:** Phase 2 — Target, Inventory & Authorization Management (Completed)  
**Implementation status:** Phase 2 models, Alembic migration (`0002_phase2_targets_auth_audit`), SSRF/DNS target safety, deny-by-default authorization gateway, API routes, audit logs, and tests are implemented and verified.  
**Last updated:** 2026-12-20

## Confirmed decisions
- Hybrid OpenAI API + local models (Ollama).
- Own vulnerable lab (OWASP Juice Shop) + explicitly authorized external websites.
- Both automatic passive discovery and manual target submission.
- React + TypeScript + Vite + Tailwind CSS, FastAPI, PostgreSQL 16 (host port 5433 via Docker Compose), SQLAlchemy 2.x + Alembic, Redis 7 (idle until Phase 6).
- REST API versioning convention: `/api/v1/...`.
- Discovery is strictly independent from authorization and active scanning.

## Completed (Phases 0–2)
- [x] Phase 0: Monorepo docs, `docs/THREAT_MODEL.md`, `docs/PHASE_1_BACKLOG.md`, `OPEN_QUESTIONS.md`, Git repo initialized and pushed.
- [x] Phase 1: Docker Compose (PostgreSQL 16 + Redis 7), FastAPI backend (`/api/v1/health`), Alembic baseline, React + TypeScript + Vite frontend.
- [x] Phase 2: `targets`, `authorizations`, `scope_rules`, and `audit_logs` models + migration `0002_phase2_targets_auth_audit`.
- [x] Phase 2: SSRF/DNS/prohibited-IP validation and Lab Mode allowlist (`backend/app/services/target_safety.py`).
- [x] Phase 2: Deny-by-default server-side authorization decision service (`backend/app/services/authorization_service.py`).
- [x] Phase 2: `/api/v1/targets`, `/api/v1/authorizations`, `/api/v1/authorizations/check`, `/api/v1/authorizations/{id}/revoke`, and `/api/v1/audit-logs`.
- [x] Phase 2: `ruff check .` (0 errors) and `pytest -v` (11 passed).

## Pending (Next: Phase 3)
- [ ] OWASP ZAP isolated lab scanner adapter & worker execution.
- [ ] Semgrep, Trivy, and Gitleaks scanner adapters.
- [ ] Normalized finding schema & immutable raw evidence storage.
- [ ] Rate limits, timeouts, cancellation, and error handling.

## Next task
Start **Phase 3 — Security Scanner Integration** upon user approval.
