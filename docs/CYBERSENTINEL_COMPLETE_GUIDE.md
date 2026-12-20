# CyberSentinel — Complete Technical Guide & Operations Manual (Phases 0–8)

## 1. What We Built (Phases 0–8 Summary)
**CyberSentinel** is an AI-powered website security intelligence and authorized assessment platform built strictly around two authorization-independent pillars:
1. **Website Discovery & Intelligence (Passive):** Records domain observations, separated dates (`registered_at`, `first_seen_at`, `launch_estimate` with provenance/confidence), technology fingerprints, and published security contacts. **Discovery never authorizes or triggers active testing.**
2. **Authorized Security Assessment & Remediation (Active, Server-Side Gated):** Registers owned/authorized targets, verifies scope and evidence, enforces deny-by-default authorization **twice** (at job creation and immediately before scanner launch), stores SHA-256-hashed raw evidence and normalized findings, runs bounded LangGraph AI investigations, correlates findings with grounded RAG references, generates PDF reports, tracks posture timelines, and enforces human approval for responsible disclosures.

| Phase | Deliverable | Key Files |
|---|---|---|
| **0** | Product readiness, threat model, backlog, Git repo | `AGENTS.md`, `docs/THREAT_MODEL.md`, `docs/PHASE_1_BACKLOG.md`, `OPEN_QUESTIONS.md` |
| **1** | Foundation: FastAPI, React/Vite, PostgreSQL 16, Redis 7, Alembic | `docker-compose.yml`, `backend/app/main.py`, `backend/app/api/v1/health.py`, `frontend/` |
| **2** | Target inventory, SSRF/DNS/redirect safety, deny-by-default authorization gateway, audit logs | `backend/app/services/target_safety.py`, `authorization_service.py`, `api/v1/targets.py`, `api/v1/authorizations.py` |
| **3** | Scanner adapter contract (`zap`, `semgrep`, `trivy`, `gitleaks`), double auth gate, SHA-256 evidence | `backend/app/scanners/*`, `services/scan_service.py`, `api/v1/scans.py` |
| **4** | Bounded 5-node LangGraph workflow, hybrid OpenAI/Ollama providers, token/cost budget guard | `backend/app/agents/providers.py`, `agents/workflow.py`, `services/agent_service.py`, `api/v1/agents.py` |
| **5** | RAG knowledge store, vector evaluation (`OQ-02`), correlation engine, risk scoring, framework-aware remediation | `backend/app/services/knowledge_service.py`, `correlation_service.py`, `api/v1/intelligence.py`, `docs/VECTOR_STORE_EVALUATION.md` |
| **6** | Passive discovery, pure-Python `%PDF-1.4` reports + download, approval-gated disclosures, posture snapshots, Celery scaffold | `backend/app/services/report_service.py`, `automation_service.py`, `workers/celery_app.py`, `api/v1/automation.py` |
| **7** | End-to-end 6-tab React + TypeScript dashboard connected to real `/api/v1/*` APIs | `frontend/src/api.ts`, `frontend/src/App.tsx` |
| **8** | Hardened non-root Dockerfiles, GitHub Actions CI, Prometheus `/metrics`, runbooks, security tests | `backend/Dockerfile`, `frontend/Dockerfile`, `.github/workflows/ci.yml`, `backend/app/api/v1/metrics.py`, `monitoring/prometheus.yml`, `docs/RUNBOOK_OPERATIONS.md`, `docs/RELEASE_CHECKLIST.md` |

---

## 2. Technology Stack & Dependencies Used

### Backend (`backend/requirements.txt`)
- **Framework:** FastAPI `0.115.6`, Uvicorn `0.34.0`
- **Config & Validation:** `pydantic-settings` `2.7.1`, `email-validator` `2.2.0`
- **Database & Migrations:** SQLAlchemy `2.0.37`, Alembic `1.14.1`, `psycopg[binary]` `3.2.4`
- **Agent Orchestration & HTTP:** `langgraph` `0.2.69`, `httpx` `0.28.1`
- **Quality & Testing:** `pytest` `8.3.4`, `ruff` `0.9.3`

### Frontend (`frontend/package.json`)
- React `19`, TypeScript `5.7`, Vite `6.4`, Tailwind CSS `4`

### Infrastructure (`docker-compose.yml`)
- **PostgreSQL 16** (`postgres:16-alpine`) — mapped to host port **`5433`** (avoids colliding with local host PostgreSQL on `5432`)
- **Redis 7** (`redis:7-alpine`) — mapped to host port **`6379`** (broker foundation for Celery)
- **Optional Lab Target:** OWASP Juice Shop (`bkimminich/juice-shop:latest`) under `profiles: ["lab"]`, bound to `127.0.0.1:3000` on `cybersentinel_lab_net`

### Database Migrations (Alembic)
1. `0001_initial_baseline` — baseline migration tracking
2. `0002_phase2_targets_auth_audit` — `targets`, `authorizations`, `scope_rules`, `audit_logs`
3. `0003_phase3_scans_findings` — `scan_jobs`, `evidence`, `findings`
4. `0004_phase4_agent_runs` — `agent_runs`
5. `0005_phase5_rag_correlation` — `knowledge_documents`, `knowledge_chunks`, `vulnerability_relations`, `remediations`
6. `0006_phase6_intel_automation` — `domain_observations`, `reports`, `disclosures`, `posture_snapshots`

---

## 3. Working Capabilities & API Reference

### Health & Observability
- `GET /api/v1/health` — API + live PostgreSQL connectivity check (`200 ok` / `503 degraded`)
- `GET /metrics` — Prometheus exposition format metrics (uptime, target/scan/finding/observation/agent_run counts)
- `GET /docs` — Interactive Swagger UI (OpenAPI)

### Targets, Authorizations & Audit
- `POST /api/v1/targets` — Register target (always starts as `passive_only`; SSRF/DNS validated)
- `GET /api/v1/targets`, `GET /api/v1/targets/{id}` — List/inspect targets
- `PATCH /api/v1/targets/{id}` — Update metadata (blocks direct `status="authorized"` bypass)
- `DELETE /api/v1/targets/{id}` — Audited delete
- `POST /api/v1/authorizations` — Create authorization + scope rules (validates `scope_rule.expires_at <= auth.expires_at`)
- `GET /api/v1/authorizations`, `GET /api/v1/authorizations/{id}` — List/inspect authorizations
- `POST /api/v1/authorizations/{id}/revoke` — Revoke authorization and set target to `revoked`
- `POST /api/v1/authorizations/check` — Deny-by-default server-side decision check (logged in `audit_logs`)
- `GET /api/v1/audit-logs` — Read-only security decision & event trail

### Scanners, Jobs, Evidence & Findings
- `GET /api/v1/scanners` — Lists `zap`, `semgrep`, `trivy`, `gitleaks` with real host availability
- `POST /api/v1/scans` — Queues scan job (Gate 1: server-side auth check)
- `GET /api/v1/scans`, `GET /api/v1/scans/{id}` — List/inspect scan jobs
- `POST /api/v1/scans/{id}/execute` — Executes scan (Gate 2: re-checks auth immediately before launch; blocks revoked/expired jobs)
- `POST /api/v1/scans/{id}/cancel` — Cancels queued/running scan job
- `GET /api/v1/scans/{id}/evidence` — Lists immutable raw evidence metadata & SHA-256 hash
- `GET /api/v1/findings`, `GET /api/v1/findings/{id}` — Filter/inspect normalized findings
- `POST /api/v1/targets/{id}/retest` — Schedules authorized retest (403 if auth missing/expired/revoked)

### Agentic AI (Phase 4)
- `POST /api/v1/agents/investigate/{finding_id}` — Runs bounded 5-node LangGraph DAG (`analyze_finding` → `validate_evidence` → `assess_risk` → `propose_remediation` → `prepare_report`) with `<untrusted_scanner_evidence>` prompt-injection delimiters, token budget guard, and cost tracking
- `GET /api/v1/agents/runs`, `GET /api/v1/agents/runs/{run_id}` — Inspect traceable completed/failed runs

### RAG, Correlation & Remediation (Phase 5)
- `POST /api/v1/knowledge/documents`, `GET /api/v1/knowledge/documents` — Ingest/list docs with provenance (`source_name`, `source_version`, `license_info`, `retrieved_at`)
- `GET /api/v1/knowledge/search?q=...&cwe_id=...` — Ranked CWE + lexical retrieval
- `POST /api/v1/findings/correlate`, `GET /api/v1/findings/{id}/relations` — Build/inspect explainable `duplicate`, `shared_root_cause`, and `same_location` links
- `POST /api/v1/findings/{id}/remediation?framework=fastapi` — Generate grounded, framework-aware remediation proposal (`review_state="proposed"`) with explainable `risk_score` and `risk_factors`
- `GET /api/v1/remediations`, `PATCH /api/v1/remediations/{id}/review` — Human developer review transition

### Passive Discovery, Reports, Disclosures & Posture (Phase 6)
- `POST /api/v1/discovery/observations`, `GET /api/v1/discovery/observations` — Record/list passive observations (`registered_at`, `first_seen_at`, `launch_estimate` separated; never creates targets or scans)
- `POST /api/v1/reports`, `GET /api/v1/reports`, `GET /api/v1/reports/{id}/download` — Generate/list/safely download `%PDF-1.4` reports
- `POST /api/v1/disclosures`, `GET /api/v1/disclosures` — Create/list draft-only disclosures
- `POST /api/v1/disclosures/{id}/approve` → `POST /api/v1/disclosures/{id}/send` (`403` without approval) → `POST /api/v1/disclosures/{id}/acknowledge`
- `POST /api/v1/posture/{target_id}/snapshots`, `GET /api/v1/posture/{target_id}/snapshots` — Capture/view posture timeline snapshots

---

## 4. How to Start CyberSentinel (Windows PowerShell)

### Prerequisites
- Docker Desktop running (`C:\Users\shahm\AppData\Local\Programs\DockerDesktop\resources\bin\docker.exe`)
- Python 3.12 (`backend\.venv` already created and populated)
- Node.js & npm (`frontend\node_modules` already installed)

### Step 1: Ensure `.env` exists
```powershell
Copy-Item .env.example .env
```

### Step 2: Start PostgreSQL & Redis (Docker)
```powershell
$env:Path += ";C:\Users\shahm\AppData\Local\Programs\DockerDesktop\resources\bin"
docker compose up -d
docker compose ps
```
*(Optional — start the isolated OWASP Juice Shop lab target only when running lab scans:)*
```powershell
docker compose --profile lab up -d
```

### Step 3: Apply Database Migrations & Start Backend API
```powershell
Set-Location backend
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```
- API Docs: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/api/v1/health`
- Metrics: `http://localhost:8000/metrics`

### Step 4: Start Frontend Dashboard (in a second terminal)
```powershell
Set-Location frontend
npm run dev
```
- Open **`http://localhost:5173`** in your browser.

---

## 5. How to Operate the Full Workflow

1. **Register a Lab Target** in the **Targets** tab (`http://localhost:3000`, mode = `lab`). It starts as `passive_only` — scanning is blocked.
2. **Grant Explicit Authorization** via `http://localhost:8000/docs` → `POST /api/v1/authorizations` with `evidence_reference`, `verified_by`, `valid_from`, `expires_at`, and `scope_rules` (`allowed_hosts: ["localhost"]`, `allowed_test_types: ["zap_baseline"]`). Target status flips to `authorized`.
3. **Check Authorization** via `POST /api/v1/authorizations/check` — returns `allowed: true` + rate/concurrency limits and logs to `audit_logs`.
4. **Queue & Execute a Scan** via `POST /api/v1/scans` then `POST /api/v1/scans/{id}/execute` (requires Docker/ZAP, Semgrep, Trivy, or Gitleaks installed for live execution; otherwise reports explicit error).
5. **Run AI Investigation** via `POST /api/v1/agents/investigate/{finding_id}` (set `LLM_PROVIDER=ollama` with local Ollama running, or `LLM_PROVIDER=openai` with `OPENAI_API_KEY` in `.env`).
6. **Correlate & Remediate** via `POST /api/v1/findings/correlate` and `POST /api/v1/findings/{id}/remediation?framework=fastapi`.
7. **Generate & Download PDF Report** from the **Targets** tab (`Generate PDF`) and **Reports & Disclosures** tab (`Download PDF`).
8. **Manage Disclosures** in the **Reports & Disclosures** tab (`draft` → `Approve` → `Mark Sent` → `Acknowledge`).
9. **Review Audit Trail & Agent Runs** in the **Audit & Agents** tab.

---

## 6. Verification Commands
```powershell
# Backend
Set-Location backend
.\.venv\Scripts\pip.exe check
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\pytest.exe -v

# Frontend
Set-Location frontend
npm run typecheck
npm run build
```

---

## 7. Security Boundaries & Known MVP Limitations
- **Auth/RBAC (`OQ-01`):** User login/JWT/multi-tenant RBAC is not yet implemented; run locally or behind an authenticated reverse proxy before public exposure.
- **Live external scanners & connectors:** `zap`, `semgrep`, `trivy`, `gitleaks`, RDAP/CT polling, Celery beat, and SMTP delivery require external runtimes/credentials and never return fake success when unconfigured.
- **Semantic vector search (`OQ-02`):** Phase 5 uses PostgreSQL lexical/CWE ranking; `pgvector` or `Qdrant` can be added behind `knowledge_service.search_knowledge()`.
- **Local storage:** Raw evidence (`backend/.evidence/`) and PDF reports (`backend/.reports/`) are gitignored; use encrypted object storage in production.
