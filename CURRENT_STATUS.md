# Current Status

**Project:** CyberSentinel  
**Working sequence:** Phases 0–8  
**Current phase:** Phase 1 — Foundation & Environment Setup (Completed)  
**Implementation status:** Phase 1 foundation is running and verified (FastAPI, React + TypeScript + Vite, PostgreSQL 16 + Redis 7 via Docker Compose, Alembic baseline migration, and smoke tests).  
**Last updated:** 2026-12-20

## Confirmed decisions
- Hybrid OpenAI API + local models (Ollama).
- Own vulnerable lab (OWASP Juice Shop) + explicitly authorized external websites.
- Both automatic passive discovery and manual target submission.
- React + TypeScript + Vite + Tailwind CSS, FastAPI, PostgreSQL 16 (host port 5433 via Docker Compose), SQLAlchemy 2.x + Alembic, Redis 7 (idle until Phase 6).
- REST API versioning convention: `/api/v1/...`.
- Discovery is strictly independent from authorization and active scanning.

## Completed (Phase 0 & Phase 1)
- [x] Phase 0: Monorepo docs, `docs/THREAT_MODEL.md`, `docs/PHASE_1_BACKLOG.md`, `OPEN_QUESTIONS.md`, Git repo initialized and pushed.
- [x] Phase 1: `docker-compose.yml` for PostgreSQL 16 (port 5433) and Redis 7 (port 6379).
- [x] Phase 1: FastAPI backend (`backend/`) with centralized config, JSON logging, `GET /api/v1/health`, SQLAlchemy + Alembic baseline migration (`0001_initial_baseline`).
- [x] Phase 1: React + TypeScript + Vite + Tailwind CSS frontend (`frontend/`) with live API health check.
- [x] Phase 1: `ruff`, `pytest` (2 passed), live DB health check (`200 OK`), `tsc --noEmit`, and `vite build` verified.

## Pending (Next: Phase 2)
- [ ] Target registration & inventory models, migrations, and API routes.
- [ ] Operating modes (Lab Mode vs Authorized Assessment Mode) and target statuses.
- [ ] Authorization evidence, scope rules, SSRF/DNS validation, and server-side authorization decision service.
- [ ] Audit logging for authorization and scope decisions.

## Next task
Start **Phase 2 — Target, Inventory & Authorization Management** upon user approval.
