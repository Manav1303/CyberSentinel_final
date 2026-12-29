# CyberSentinel

**Current priority** — [Verify the release candidate](HANDOVER.md). See the
[release checklist](docs/RELEASE_CHECKLIST.md) and [operations runbook](docs/RUNBOOK_OPERATIONS.md).

### Review access

Single-user development without accounts requires a loopback client. Keep this mode isolated from proxies. For a single-user Docker Desktop dashboard, set LOCAL_DOCKER_DASHBOARD=true and ACCESS_ACCOUNTS=[] in the private .env only. Keep port 8000 bound to 127.0.0.1. Local users and trusted bridge clients may have owner access. Disable this setting on shared machines.

For shared deployments, configure ACCESS_ACCOUNTS with a name, role and exactly one identity per account. Use a verified google_sub for [Google sign-in](docs/GOOGLE_LOGIN.md) or the lowercase SHA-256 digest of a unique high-entropy bearer token for manual access. Keep credentials private and use HTTPS. Follow the shared configuration check in the runbook before deployment.

Reviewers can read dashboard records and reports and update finding status with a reason. Admins have full API access including raw evidence. Roles span all targets. Sign out before switching accounts.


AI-powered website security intelligence, authorized vulnerability assessment, remediation, and responsible-disclosure platform.

## Important Project Boundary

Website discovery is passive intelligence and does **not** grant permission to scan. Active security testing is permitted only against:
- intentionally vulnerable applications and infrastructure that the project owner controls (Lab Mode); or
- external assets with documented, current, explicit authorization and a validated scope (Authorized Assessment Mode).

No agent, LLM, scheduler, or scanner may bypass the authorization gateway. Public security contacts or disclosure policies are not permission to test.

---

## Local Development Setup (Phase 1)

### Prerequisites
- Python 3.11+
- Node.js 22.6+ and npm for the TypeScript test commands
- Docker Desktop (for PostgreSQL 16 and Redis 7)

### 1. Environment Configuration
```powershell
if (-not (Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
```
Review `.env` if you need custom local ports or credentials. Never commit `.env`.

### 2. Start Infrastructure (PostgreSQL & Redis)
```powershell
docker compose up -d --wait postgres redis
docker compose ps
```

### 3. Backend Setup & Migrations
```powershell
python -m venv backend\.venv
backend\.venv\Scripts\pip.exe install -r backend\requirements.txt

# Apply Alembic migrations
Set-Location backend
.\.venv\Scripts\alembic.exe upgrade head

# Run backend API (http://localhost:8000)
.\.venv\Scripts\uvicorn.exe app.main:app --reload
```

### 4. Frontend Setup
Leave the API running. Open a second terminal at the repository root.
```powershell
Set-Location frontend
npm ci
npm run dev
```
Open `http://localhost:5173` in your browser to verify live connectivity to `GET /api/v1/health`.

### 5. Verification Commands
Open another terminal at the repository root. Use the same Node.js major version as CI.
```powershell
# Backend tests & lint
Push-Location backend
.\.venv\Scripts\pytest.exe
.\.venv\Scripts\ruff.exe check .
Pop-Location

# Frontend typecheck & production build
Push-Location frontend
npm run typecheck
node --experimental-strip-types --test report.test.mjs connection.test.mjs targetView.test.mjs review.test.mjs bundle.test.mjs
npm run build
Pop-Location
```

---

## Documentation
- [AGENTS.md](AGENTS.md) — engineering rules and mandatory cybersecurity guardrails.
- [CURRENT_STATUS.md](CURRENT_STATUS.md) — current phase status and next task.
- [HANDOVER.md](HANDOVER.md) — latest handover notes.
- [OPEN_QUESTIONS.md](OPEN_QUESTIONS.md) — unresolved architectural/operational decisions.
- `docs/` — `PROJECT_MASTER.md`, `ROADMAP_0-8.md`, `ARCHITECTURE.md`, `SECURITY_GUARDRAILS.md`, `TECH_STACK.md`, `DATA_MODEL.md`, `THREAT_MODEL.md`, `ACCEPTANCE_CRITERIA.md`, `PHASE_1_BACKLOG.md`, and `docs/phases/PHASE_0.md`–`PHASE_8.md`.
