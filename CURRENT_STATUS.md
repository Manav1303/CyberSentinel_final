# Current Status

**Project:** CyberSentinel  
**Working sequence:** Phases 0–8  
**Current phase:** Phase 5 — RAG, Correlation & Remediation Intelligence (Completed)  
**Implementation status:** Phase 4 token/cost budget + false-positive eval completed; Phase 5 RAG knowledge store, Alembic migration (`0005_phase5_rag_correlation`), explainable correlation engine, contextual risk scoring, framework-aware remediation proposals, vector store evaluation doc, and tests are implemented and verified.  
**Last updated:** 2026-12-20

## Confirmed decisions
- Hybrid OpenAI API + local models (Ollama).
- Own vulnerable lab (OWASP Juice Shop) + explicitly authorized external websites.
- Both automatic passive discovery and manual target submission.
- React + TypeScript + Vite + Tailwind CSS, FastAPI, PostgreSQL 16 (host port 5433 via Docker Compose), SQLAlchemy 2.x + Alembic, Redis 7 (idle until Phase 6).
- REST API versioning convention: `/api/v1/...`.
- Discovery is strictly independent from authorization and active scanning.

## Completed (Phases 0–5)
- [x] Phase 0: Monorepo docs, `docs/THREAT_MODEL.md`, `docs/PHASE_1_BACKLOG.md`, `OPEN_QUESTIONS.md`, Git repo initialized.
- [x] Phase 1: Docker Compose (PostgreSQL 16 + Redis 7), FastAPI backend (`/api/v1/health`), Alembic baseline, React + TypeScript + Vite frontend.
- [x] Phase 2: Targets full CRUD, authorizations + scope rules, redirect/SSRF/DNS validation, deny-by-default authorization gateway, and audit logs.
- [x] Phase 3: `scan_jobs`, `evidence`, `findings` models + migration `0003_phase3_scans_findings`, ZAP/Semgrep/Trivy/Gitleaks adapters, double authorization gate, SHA-256 raw evidence storage, optional `juice-shop` lab Compose profile.
- [x] Phase 4 (complete): `pip check` verified (no broken deps), `agent_runs` + migration `0004_phase4_agent_runs`, OpenAI/Ollama providers, cost estimation + `llm_max_total_tokens` budget guard, bounded 5-node LangGraph DAG, prompt-injection delimiters, and false-positive evaluation test.
- [x] Phase 5: `knowledge_documents`, `knowledge_chunks`, `vulnerability_relations`, `remediations` models + migration `0005_phase5_rag_correlation`.
- [x] Phase 5: `docs/VECTOR_STORE_EVALUATION.md` (`OQ-02`), provenance-preserving ingestion & ranked retrieval, explainable duplicate/shared-root-cause correlation, contextual risk scoring, and framework-aware remediation proposals requiring human review.
- [x] Verification: `pip check` (clean), `alembic upgrade head`, `ruff check .` (0 errors), `pytest -v` (25 passed).

## Pending (Next: Phase 6)
- [ ] Passive discovery & observation tracking (`registered_at`, `first_seen_at`, `launch_estimate` separated).
- [ ] Scheduled assessments revalidating authorization at execution time (Celery/Redis).
- [ ] PDF report generation with evidence and limitations.
- [ ] Draft-only responsible disclosure workflow requiring explicit human approval.
- [ ] Remediation tracking and authorized retest/closure workflow.

## Next task
Start **Phase 6 — Website Intelligence & Automation** upon user approval.
