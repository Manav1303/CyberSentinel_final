# Current Status

**Project:** CyberSentinel  
**Working sequence:** Phases 0–8  
**Current phase:** Phase 0 — Product & Engineering Readiness (Ready for Phase 1)  
**Implementation status:** Phase 0 documentation, threat model, Git repository, and Phase 1 backlog completed. Code implementation begins in Phase 1.  
**Last updated:** 2026-12-20

## Confirmed decisions
- Hybrid OpenAI API + local models (Ollama).
- Own vulnerable lab (OWASP Juice Shop) + explicitly authorized external websites.
- Both automatic passive discovery and manual target submission.
- React + TypeScript + Vite, FastAPI, PostgreSQL (SQLAlchemy + Alembic), Redis (idle until Phase 6).
- REST API versioning convention: `/api/v1/...`.
- Discovery is strictly independent from authorization and active scanning.

## Completed (Phase 0)
- [x] Consolidated product scope and roadmap pack organized under `docs/`.
- [x] Git repository initialized and configured with `origin` (`https://github.com/Manav1303/CyberSentinel_final.git`).
- [x] `.gitignore` and `.env.example` created.
- [x] Threat model and authorization invariants documented in `docs/THREAT_MODEL.md`.
- [x] Phase 1 backlog, lab target (OWASP Juice Shop), and evaluation dataset plan recorded in `docs/PHASE_1_BACKLOG.md`.
- [x] `OPEN_QUESTIONS.md` and `HANDOVER.md` created.

## Pending (Next: Phase 1)
- [ ] Verify Docker Desktop / `docker` CLI availability for PostgreSQL & Redis.
- [ ] Implement FastAPI backend with `/api/v1/health` and Alembic baseline.
- [ ] Implement React + TypeScript frontend shell.
- [ ] Verify end-to-end local stack and run Phase 1 tests.

## Next task
Start **Phase 1 — Foundation & Environment Setup** upon user approval.
