# Handover Notes

**Last updated:** 2026-12-20  
**Completed phase:** Phase 2 (gaps closed) & Phase 3 — Security Scanner Integration  
**Next phase:** Phase 4 — Agentic AI Architecture

## What was completed
### Phase 2 gap fixes
- Changed `TargetSafetyError` to inherit from `Exception` (not `ValueError`).
- Added `validate_redirect_destination` in `backend/app/services/target_safety.py` to enforce SSRF/DNS checks and allowed-host scope on redirects.
- Added audited `PATCH /api/v1/targets/{target_id}` (blocking direct `status="authorized"` bypass) and `DELETE /api/v1/targets/{target_id}`.
- Added `GET /api/v1/authorizations` (filterable by `target_id`) and validated `scope_rule.expires_at <= authorization.expires_at` **before** inserting into the DB session.

### Phase 3 implementation
- Added `ScanJob`, `Evidence`, and `Finding` models in `backend/app/models/entities.py` and applied Alembic migration `0003_phase3_scans_findings`.
- Built scanner adapter contract (`backend/app/scanners/base.py`), registry (`registry.py`), and adapters for `zap`, `semgrep`, `trivy`, and `gitleaks` with deterministic JSON parsers and hardened container/CLI command builders (no app secrets, no host Docker socket).
- Built `backend/app/services/scan_service.py` with mandatory double authorization re-checking (at job creation and immediately before execution), SHA-256 raw evidence storage (`.evidence/` gitignored), and cancellation.
- Added `/api/v1/scanners`, `/api/v1/scans`, `/api/v1/scans/{id}/execute`, `/api/v1/scans/{id}/cancel`, `/api/v1/scans/{id}/evidence`, and `/api/v1/findings`.
- Added optional isolated `lab` profile (`bkimminich/juice-shop`) to `docker-compose.yml` bound to `127.0.0.1:3000`.
- Added `backend/tests/test_scanners.py` covering parser normalization, passive-only blocking, execution-time revocation blocking, evidence/finding persistence, and cancellation.

## Verification results
- `alembic upgrade head`: applied `0003_phase3_scans_findings`.
- `ruff check .`: passed (0 errors).
- `pytest -v`: **19 passed** (11 Phase 1–2 tests + 2 new Phase 2 gap tests + 6 new Phase 3 tests).
- `docker compose config --quiet`: passed.

## Limitations / notes
- Scanner adapters check `shutil.which(...)` explicitly and raise `ScannerExecutionError` if the tool/container runtime is unavailable (no fake success responses).
- Live OWASP Juice Shop container is configured under `profiles: ["lab"]`; start it explicitly with `docker compose --profile lab up -d` when running live lab scans.

## Next steps (Phase 4)
1. Define `agent_runs` model and Alembic migration.
2. Build provider-agnostic LLM interface (OpenAI API + Ollama/local).
3. Implement bounded LangGraph triage/analysis workflow over stored findings, explicitly separating observed evidence from AI inference.
