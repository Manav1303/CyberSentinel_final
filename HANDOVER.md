# Handover Notes

**Last updated:** 2026-12-20  
**Completed phase:** Phases 0–8 complete (MVP ready)

## What was done in Phase 7 audit & Phase 8
### Phase 7 audit fixes
- Added **Scan Jobs** status/history table to `frontend/src/App.tsx`.
- Added **Acknowledge** action for `sent` disclosures in the disclosure approval inbox.
- Added `target="_blank" rel="noopener noreferrer"` to PDF download links.

### Phase 8 implementation
- Added hardened non-root `backend/Dockerfile` and multi-stage `frontend/Dockerfile` + `frontend/nginx.conf` (security headers).
- Added GitHub Actions CI workflow (`.github/workflows/ci.yml`) running `pip check`, `ruff check .`, `pytest -v`, `npm run typecheck`, and `npm run build`.
- Added Prometheus `/metrics` endpoint (`backend/app/api/v1/metrics.py`) and scrape config (`monitoring/prometheus.yml`).
- Added operational runbook (`docs/RUNBOOK_OPERATIONS.md`) and MVP release checklist (`docs/RELEASE_CHECKLIST.md`).
- Added security regression tests (`backend/tests/test_security_phase8.py`).

## Verification results
- `pip check`: No broken requirements found.
- `ruff check .`: passed (0 errors).
- `pytest -v`: **32 passed**.
- Frontend `npm run typecheck` & `npm run build`: passed (0 errors).

## 2026-12-23 Phase 8 deployment check

The frontend Docker build now accepts VITE_API_BASE_URL from Compose. Rebuild after changes. CI checks the packaged JavaScript for a custom URL. Docker Desktop's Linux engine was unavailable, so image execution and full service integration remain unverified. Public release remains pending access-control review (OQ-01) and release checks.
- Backend (activated project venv equivalents): `python -m pip check`, `ruff check .`, `python -m pytest -q --tb=short` passed (39 tests, two dependency warnings).
- Frontend: `npm.cmd run typecheck` and `npm.cmd run build` passed. With VITE_API_BASE_URL=https://api.ci.invalid, `npm.cmd run build -- --outDir $out` in a temporary directory embedded that URL in assets/*.js.
- Root: `docker compose config -q` passed. Compose JSON contained the override. Workflow YAML parsed. Run the new frontend CI step on a Docker host to verify the image.

### Live verification after user started Compose (2026-12-23)
Open http://localhost:8000/api/v1/health and confirm status ok and database connected. Open http://localhost:5173/ and wait for Refresh to replace Syncing. Both passed in the browser. The dashboard showed API & DB Online and 34 catalog entries. This supersedes the earlier connectivity limitation. Docker engine access from the workspace remained denied. Redis, custom image URL override and scan execution were not verified live.

### Phase 8 inventory review, 2026-12-23

All 127 previously tracked paths were present. Added two Grafana provisioning files, linked the existing dashboard, configured non-root Nginx on internal port 8080, and corrected the dashboard smoke test. The original Dockerfile already supported VITE_API_BASE_URL. Removed the redundant declaration introduced during review.

- Backend in backend/ using the project virtual environment: `ruff check .` passed, `python -m pytest -q --tb=short` passed 40 tests, `python -m pytest -q tests/test_security_phase8.py --disable-warnings` passed 3 tests. Two dependency warnings remain.
- Frontend in frontend/: `npm.cmd run typecheck` and `npm.cmd run build` passed. Registry DNS failed during Playwright installation. Verified the equivalent navigation in the browser against the running build and compared all six live metrics with dashboard queries.
- Root: `docker compose --profile monitoring config -q` and `docker compose --env-file .env.example --profile monitoring config -q` passed. Confirmed read-only mount sources and parsed workflow and monitoring YAML.
- Pending: CI browser run, rebuilt image and Grafana startup verification per docs/RUNBOOK_OPERATIONS.md. Workspace Docker access denied. Existing containers were not changed.

### 2026-12-23 Offline AI evaluation
Added synthetic retrieval and four-stage response replay, stricter evidence handling and local review instructions in docs/AGENT_EVALUATION.md. Private reviews stay under LOCALAPPDATA outside OneDrive. No new environment variables or migrations. No live retrieval, model calls, fine-tuning or deployment. In backend with the project venv, `ruff check .` passed, `python -m pytest -q --tb=short --disable-warnings` passed 47 tests with two warnings, and `python offline_eval.py` passed 6 retrieval cases with zero approved replays. Real model quality remains unmeasured.

### 2026-12-23 Local review and scoring
Added optional loopback Ollama capture, manual templates and stage pass counts. Backend venv commands: `ruff check . --fix` passed, `python -m pytest -q --tb=short --disable-warnings` passed 49 tests with two warnings, `python offline_eval.py --prepare` produced six sandbox templates and zero approved scores. Mock transport exercised 24 stage calls. No local chat model or reviewed recordings were available. Use docs/AGENT_EVALUATION.md in the host session. No weights changed.
