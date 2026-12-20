# Current Status

**Project:** CyberSentinel  
**Working sequence:** Phases 0–8  
**Current phase:** Phase 4 — Agentic AI Architecture (Completed)  
**Implementation status:** Phase 4 bounded LangGraph investigation workflow, hybrid OpenAI/Ollama provider abstraction, Alembic migration (`0004_phase4_agent_runs`), prompt-injection defenses, evidence-vs-inference separation, API routes, and tests are implemented and verified.  
**Last updated:** 2026-12-20

## Confirmed decisions
- Hybrid OpenAI API + local models (Ollama).
- Own vulnerable lab (OWASP Juice Shop) + explicitly authorized external websites.
- Both automatic passive discovery and manual target submission.
- React + TypeScript + Vite + Tailwind CSS, FastAPI, PostgreSQL 16 (host port 5433 via Docker Compose), SQLAlchemy 2.x + Alembic, Redis 7 (idle until Phase 6).
- REST API versioning convention: `/api/v1/...`.
- Discovery is strictly independent from authorization and active scanning.

## Completed (Phases 0–4)
- [x] Phase 0: Monorepo docs, `docs/THREAT_MODEL.md`, `docs/PHASE_1_BACKLOG.md`, `OPEN_QUESTIONS.md`, Git repo initialized.
- [x] Phase 1: Docker Compose (PostgreSQL 16 + Redis 7), FastAPI backend (`/api/v1/health`), Alembic baseline, React + TypeScript + Vite frontend.
- [x] Phase 2: Targets full CRUD, authorizations + scope rules, redirect/SSRF/DNS validation, deny-by-default authorization gateway, and audit logs.
- [x] Phase 3: `scan_jobs`, `evidence`, `findings` models + migration `0003_phase3_scans_findings`, ZAP/Semgrep/Trivy/Gitleaks adapters, double authorization gate, SHA-256 raw evidence storage, optional `juice-shop` lab Compose profile.
- [x] Phase 4: `agent_runs` model + migration `0004_phase4_agent_runs`.
- [x] Phase 4: `OpenAIProvider` and `OllamaProvider` abstraction with timeout, retries, token/latency tracking, and explicit failure handling (`backend/app/agents/providers.py`).
- [x] Phase 4: Bounded 5-node LangGraph DAG (`analyze_finding` → `validate_evidence` → `assess_risk` → `propose_remediation` → `prepare_report`) with `<untrusted_scanner_evidence>` prompt-injection delimiters and zero write/auth/scan tools.
- [x] Phase 4: `/api/v1/agents/investigate/{finding_id}`, `/api/v1/agents/runs`, `/api/v1/agents/runs/{run_id}`.
- [x] Verification: `alembic upgrade head`, `ruff check .` (0 errors), `pytest -v` (22 passed).

## Pending (Next: Phase 5)
- [ ] Security knowledge ingestion with source provenance (RAG).
- [ ] Evaluate Qdrant vs pgvector (`OQ-02`).
- [ ] Vulnerability correlation engine & explainable risk scoring.
- [ ] Framework-aware grounded remediation recommendations and evaluation dataset.

## Next task
Start **Phase 5 — RAG, Correlation & Remediation Intelligence** upon user approval.
