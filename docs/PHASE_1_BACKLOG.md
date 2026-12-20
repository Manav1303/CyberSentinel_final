# CyberSentinel — Phase 0 Decisions & Phase 1 Backlog

## 1. Phase 0 Baseline Decisions
- **Two-Pillar Separation:** Website Discovery & Intelligence (passive) is strictly independent from Authorized Security Assessment & Remediation (active, server-side gated).
- **MVP vs Later Versions:**
  - **MVP (v1):** Authorized auditor, scope verification, isolated scanner integration, AI finding analysis, framework-aware remediation, PDF report.
  - **v2–v4:** Newly observed domain discovery, posture timeline, multi-agent automation, disclosure workflow, developer GitHub assistant, multi-tenant RBAC.
- **API Versioning Convention:** REST endpoints under `/api/v1/...` (e.g., `/api/v1/health`).
- **Baseline Lab Target:** **OWASP Juice Shop** running in an isolated local container/network for Phase 3 scanner testing.
- **Baseline Evaluation Dataset Plan (for Phase 3–5):** Curated set of deterministic vulnerable fixtures from OWASP Juice Shop (e.g., SQLi, XSS, Broken Access Control, Security Misconfiguration) paired with expected CWE mappings and grounded remediation references.
- **Environments:** Local development (Python 3.12 + Node/Vite + Docker Compose for PostgreSQL & Redis), CI smoke/test environment (Phase 1/8).

## 2. Prioritized Phase 1 Backlog (Foundation & Environment Setup)
1. **P1-01 — Backend Skeleton:** Create `backend/app/` with FastAPI, centralized Pydantic settings, structured JSON logging, and `GET /api/v1/health`.
2. **P1-02 — Database & Migrations:** Configure SQLAlchemy 2.x + Alembic in `backend/`, add DB connectivity check to health/readiness, and create an initial baseline migration.
3. **P1-03 — Local Infrastructure:** Add `docker-compose.yml` with PostgreSQL 16 and Redis 7 (Redis idle until Phase 6) with healthchecks.
4. **P1-04 — Frontend Skeleton:** Create `frontend/` with React + TypeScript + Vite + Tailwind CSS displaying live backend/DB health status.
5. **P1-05 — Tooling & Quality:** Add `pyproject.toml` / ruff / pytest config, frontend lint/typecheck scripts, and backend smoke tests (`pytest`).
6. **P1-06 — Setup Docs & Verification:** Update `README.md` with clean-checkout setup, migration, and verification commands.
