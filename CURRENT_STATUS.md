# Current Status

**Project:** CyberSentinel  
**Working sequence:** Phases 0–8  
**Current phase:** Phase 3 — Security Scanner Integration (Completed)  
**Implementation status:** Remaining Phase 2 gaps closed; Phase 3 scanner adapter contract, ZAP/Semgrep/Trivy/Gitleaks adapters, Alembic migration (`0003_phase3_scans_findings`), double authorization gate, SHA-256 evidence persistence, isolated Juice Shop Compose profile, and tests are implemented and verified.  
**Last updated:** 2026-12-20

## Confirmed decisions
- Hybrid OpenAI API + local models (Ollama).
- Own vulnerable lab (OWASP Juice Shop) + explicitly authorized external websites.
- Both automatic passive discovery and manual target submission.
- React + TypeScript + Vite + Tailwind CSS, FastAPI, PostgreSQL 16 (host port 5433 via Docker Compose), SQLAlchemy 2.x + Alembic, Redis 7 (idle until Phase 6).
- REST API versioning convention: `/api/v1/...`.
- Discovery is strictly independent from authorization and active scanning.

## Completed (Phases 0–3)
- [x] Phase 0: Monorepo docs, `docs/THREAT_MODEL.md`, `docs/PHASE_1_BACKLOG.md`, `OPEN_QUESTIONS.md`, Git repo initialized.
- [x] Phase 1: Docker Compose (PostgreSQL 16 + Redis 7), FastAPI backend (`/api/v1/health`), Alembic baseline, React + TypeScript + Vite frontend.
- [x] Phase 2 (complete): `targets` full CRUD (`POST/GET/PATCH/DELETE` with direct-authorize bypass blocked), `authorizations` listing + scope-expiry validation, `validate_redirect_destination` SSRF/scope helper, `TargetSafetyError(Exception)`, deny-by-default authorization gateway, and audit logs.
- [x] Phase 3: `scan_jobs`, `evidence`, and `findings` models + migration `0003_phase3_scans_findings`.
- [x] Phase 3: Scanner adapter contract + `zap`, `semgrep`, `trivy`, and `gitleaks` adapters with hardened isolation commands and deterministic JSON parsers.
- [x] Phase 3: Double authorization gate (`create_scan_job` and `execute_scan_job`), SHA-256 raw evidence storage (`.evidence/` gitignored), cancellation, and `/api/v1/scanners`, `/api/v1/scans`, `/api/v1/findings`.
- [x] Phase 3: Optional isolated `lab` profile (`bkimminich/juice-shop`) in `docker-compose.yml` bound to `127.0.0.1:3000`.
- [x] Verification: `alembic upgrade head`, `ruff check .` (0 errors), `pytest -v` (19 passed).

## Pending (Next: Phase 4)
- [ ] LangGraph bounded workflow operating on stored findings/evidence.
- [ ] Configurable hybrid LLM provider interface (OpenAI API + Ollama/local).
- [ ] Evidence vs inference separation and traceable `agent_runs` persistence.
- [ ] Note on live scanner execution: ZAP/Semgrep/Trivy/Gitleaks binaries are not assumed pre-installed on host; adapters report explicit availability status and execute cleanly when Docker/CLI tools are available.

## Next task
Start **Phase 4 — Agentic AI Architecture** upon user approval.
